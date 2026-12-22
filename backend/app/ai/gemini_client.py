from fastapi import HTTPException
from google import genai
from google.genai import errors, types
import httpx
import httpx2

from app.config import setting

def status():
    return {"configured": bool(setting("GEMINI_API_KEY") and setting("GEMINI_MODEL")),
            "model": setting("GEMINI_MODEL") or None,
            "business_data_enabled": setting("ALLOW_GEMINI_BUSINESS_DATA").lower() == "true"}

def connect():
    state = status()
    if not state["configured"]:
        raise HTTPException(503, "AI is not configured. Set GEMINI_API_KEY and GEMINI_MODEL in the backend environment.")
    return genai.Client(api_key=setting("GEMINI_API_KEY"),
                        http_options=types.HttpOptions(timeout=15000, retry_options=types.HttpRetryOptions(attempts=1)))

def check_connection():
    state = status()
    try:
        with connect() as client:
            client.models.get(model=state["model"])
    except (errors.APIError, httpx.TransportError, httpx2.TransportError, OSError) as exc:
        raise HTTPException(502, "Gemini connection failed. Check the key, model, and network.") from exc
    return state | {"connection": "verified"}
