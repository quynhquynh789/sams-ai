from collections import defaultdict, deque
from threading import Lock
from time import monotonic

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select

from app.ai import chatbot
from app.database import session
from app.middleware.auth import current_user
from app.models import Conversation
from app.services.retail import row

router = APIRouter(prefix="/chat", tags=["AI assistant"])
calls = defaultdict(deque)
lock = Lock()
busy = set()

class Title(BaseModel):
    title: str = Field(default="New conversation", min_length=1, max_length=150)

class ChatInput(BaseModel):
    conversation_id: int | None = Field(default=None, gt=0)
    message: str = Field(default="", max_length=4000)
    regenerate: bool = False

    @model_validator(mode="after")
    def required_message(self):
        if self.regenerate and self.conversation_id is None:
            raise ValueError("Regeneration requires a conversation")
        if not self.regenerate and not self.message.strip():
            raise ValueError("Enter a message")
        return self

@router.post("")
def respond(payload: ChatInput, user=Depends(current_user), db=Depends(session)):
    user_id = user.id
    now = monotonic()
    with lock:
        recent = calls[user_id]
        while recent and now - recent[0] >= 60:
            recent.popleft()
        if user_id in busy:
            raise HTTPException(409, "An AI request is already running for this account")
        if len(recent) >= 6:
            raise HTTPException(429, "AI request limit reached. Try again in a minute.")
        recent.append(now)
        busy.add(user_id)
    try:
        return chatbot.respond(db, user, payload)
    finally:
        with lock:
            busy.remove(user_id)

@router.get("/conversations")
def conversations(user=Depends(current_user), db=Depends(session)):
    return [row(chat) for chat in db.scalars(select(Conversation).where(
        Conversation.user_id == user.id).order_by(Conversation.updated_at.desc()).limit(100))]

@router.post("/conversations", status_code=201)
def create(payload: Title, user=Depends(current_user), db=Depends(session)):
    chat = chatbot.start(db, user.id, payload.title.strip() or "New conversation")
    db.commit()
    return row(chat)

@router.get("/conversations/{item_id}")
def conversation(item_id: int, user=Depends(current_user), db=Depends(session)):
    return row(chatbot.owned(db, user.id, item_id))

@router.patch("/conversations/{item_id}")
def rename(item_id: int, payload: Title, user=Depends(current_user), db=Depends(session)):
    chat = chatbot.owned(db, user.id, item_id)
    chat.title = payload.title.strip() or "New conversation"
    db.commit()
    return row(chat)

@router.delete("/conversations/{item_id}")
def delete(item_id: int, user=Depends(current_user), db=Depends(session)):
    db.delete(chatbot.owned(db, user.id, item_id))
    db.commit()
    return {"deleted": True}

@router.get("/conversations/{item_id}/messages")
def messages(item_id: int, user=Depends(current_user), db=Depends(session)):
    return [row(item) for item in chatbot.owned(db, user.id, item_id).messages]
