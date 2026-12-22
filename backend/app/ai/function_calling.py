import json
import logging
from time import monotonic, sleep

import httpx
import httpx2
from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from google.genai import errors, types

from app.ai.gemini_client import connect, status
from app.ai.prompts import SYSTEM_PROMPT
from app.ai.tool_registry import declarations, execute

MAX_ROUNDS = 4
MAX_CALLS = 10
logger = logging.getLogger(__name__)

def provider_payload(result):
    if not result.get("ok"):
        return result
    value = result["data"]
    rows = value if isinstance(value, list) else value.get("rows") if isinstance(value, dict) else None
    if rows:
        compact = [{key: cell for key, cell in row.items() if key not in {
            "image_url", "created_at", "updated_at", "probabilities"
        }} for row in rows[:20]]
        payload = result | {"data": compact if isinstance(value, list) else value | {"rows": compact}}
        if len(rows) > len(compact):
            payload |= {"total_rows": len(rows), "preview_only": True}
            if "date" in rows[0]:
                payload["period"] = {"start": rows[0]["date"], "end": rows[-1]["date"]}
                payload["period_totals"] = {key: sum(row[key] for row in rows)
                                            for key in ("revenue", "profit", "predicted") if key in rows[0]}
    else:
        payload = result
    if len(json.dumps(payload, ensure_ascii=False).encode()) > 12_000:
        return {"ok": False, "error": "Result is too large; request a shorter period or one product."}
    return payload

def generate(client, model, contents, config, deadline, retry_available):
    while True:
        remaining = deadline - monotonic()
        if remaining <= 0:
            raise HTTPException(504, "AI response exceeded the time limit")
        config.http_options = types.HttpOptions(timeout=min(15000, max(1, int(remaining * 1000))),
                                                retry_options=types.HttpRetryOptions(attempts=1))
        try:
            return client.models.generate_content(model=model, contents=contents, config=config), retry_available
        except errors.APIError as exc:
            if exc.code == 503 and retry_available and deadline - monotonic() >= 3:
                retry_available = False
                sleep(0.8)
                continue
            raise

def agent(db, history):
    state = status()
    contents = [types.Content(role="model" if item["role"] == "assistant" else "user",
                              parts=[types.Part.from_text(text=item["content"])]) for item in history]
    results = []
    deadline = monotonic() + 45
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT + " Treat preview_only rows as partial. Use period_totals for full-period totals.",
        max_output_tokens=2048,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        tools=declarations() if state["business_data_enabled"] else None,
    )
    retry_available = True
    with connect() as client:
        for round_index in range(MAX_ROUNDS):
            try:
                response, retry_available = generate(
                    client, state["model"], contents, config, deadline, retry_available)
            except errors.APIError as exc:
                stage = "tool response" if round_index else "initial request"
                logger.warning("Gemini upstream HTTP %s during %s", exc.code, stage)
                if exc.code == 400:
                    raise HTTPException(502, f"Gemini rejected the {stage} (upstream HTTP 400).") from exc
                if exc.code == 503:
                    raise HTTPException(503, "Gemini is temporarily unavailable. Try again in a few minutes.") from exc
                if exc.code == 429:
                    raise HTTPException(429, "Gemini rate limit or quota reached. Check usage or try again later.") from exc
                raise HTTPException(502, "Gemini did not accept the request. Check the key, model, and quota.") from exc
            except (TimeoutError, httpx.TimeoutException, httpx2.TimeoutException) as exc:
                raise HTTPException(504, "Gemini connection timed out") from exc
            except (OSError, httpx.TransportError, httpx2.TransportError) as exc:
                raise HTTPException(502, "Gemini connection failed") from exc
            candidate = response.candidates[0].content if response.candidates else None
            parts = candidate.parts if candidate and candidate.parts else []
            calls = [part.function_call for part in parts if part.function_call]
            if not calls:
                message = "".join(part.text or "" for part in parts if not part.thought).strip()
                if not message:
                    raise HTTPException(502, "Gemini returned no usable response")
                return message, results
            if not state["business_data_enabled"]:
                raise HTTPException(403, "Business tool access is disabled")
            if len(results) + len(calls) > MAX_CALLS:
                raise HTTPException(422, "The question requires too many tool calls")
            contents.append(candidate)
            tool_parts = []
            for call in calls:
                result = jsonable_encoder(execute(db, call.name, call.args))
                results.append({"name": call.name, **result})
                tool_parts.append(types.Part(function_response=types.FunctionResponse(
                    name=call.name, id=call.id, response=provider_payload(result))))
            db.rollback()
            contents.append(types.Content(role="user", parts=tool_parts))
    raise HTTPException(422, "AI tool round limit reached. Try a narrower question.")
