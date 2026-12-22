from sqlalchemy import select
from fastapi import HTTPException

from app.ai.function_calling import agent
from app.ai.gemini_client import status
from app.config import now
from app.models import Conversation, Message

HISTORY_MESSAGES = 12
HISTORY_CHARS = 12_000

def recent_context(messages):
    remaining = HISTORY_CHARS
    selected = []
    for item in reversed(messages[-HISTORY_MESSAGES:]):
        if len(item["content"]) > remaining:
            break
        selected.append(item)
        remaining -= len(item["content"])
    while selected and selected[-1]["role"] != "user":
        selected.pop()
    return list(reversed(selected))

def owned(db, user_id, conversation_id):
    result = db.scalar(select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user_id))
    if not result:
        raise HTTPException(404, "Conversation not found")
    return result

def start(db, user_id, title):
    chat = Conversation(user_id=user_id, title=title)
    db.add(chat)
    return chat

def presentation(results):
    table, chart = None, None
    for result in results:
        if not result.get("ok"):
            continue
        values = result["data"]
        if isinstance(values, dict):
            values = values.get("rows")
        if not isinstance(values, list) or not values:
            continue
        if "date" in values[0]:
            keys = [key for key in ("actual", "predicted", "revenue", "profit") if key in values[0]]
            if keys:
                chart = {"type": "line", "title": result["name"].replace("_", " ").title(),
                         "labels": [item["date"] for item in values],
                         "datasets": [{"label": key, "data": [item[key] for item in values]} for key in keys]}
        else:
            table = [{key: value for key, value in item.items() if isinstance(value, (str, int, float))}
                     for item in values[:40]]
    return {"tools_used": [item["name"] for item in results], "table": table, "chart": chart}

def respond(db, user, payload):
    chat = owned(db, user.id, payload.conversation_id) if payload.conversation_id else None
    saved = list(reversed(db.scalars(select(Message).where(Message.conversation_id == chat.id)
                                    .order_by(Message.id.desc()).limit(HISTORY_MESSAGES + 1)).all())) if chat else []
    original = saved[:-1] if payload.regenerate else saved
    business_enabled = status()["business_data_enabled"]
    history = [{"role": item.role, "content": item.content} for item in original
               if business_enabled or not item.tool_name]
    if payload.regenerate:
        if len(saved) < 2 or saved[-1].role != "assistant" or saved[-2].role != "user":
            raise HTTPException(409, "There is no response to regenerate")
    else:
        history.append({"role": "user", "content": payload.message.strip()})
    # Release the read transaction while waiting on the remote provider.
    db.rollback()
    message, tool_results = agent(db, recent_context(history))
    if chat is None:
        chat = start(db, user.id, payload.message.strip()[:70])
        db.flush()
    else:
        chat = owned(db, user.id, payload.conversation_id)
    if payload.regenerate:
        db.delete(saved[-1])
    else:
        db.add(Message(conversation_id=chat.id, role="user", content=payload.message.strip()))
    display = presentation(tool_results)
    db.add(Message(conversation_id=chat.id, role="assistant", content=message,
                   tool_name=",".join(display["tools_used"]), tool_result=display))
    chat.updated_at = now()
    db.commit()
    return {"conversation_id": chat.id, "message": message, **display}

