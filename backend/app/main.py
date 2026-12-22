import json
import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException
from starlette.middleware.base import BaseHTTPMiddleware

from app.ai.gemini_client import check_connection, status as ai_status
from app.config import now, setting
from app.database import Session, engine
from app.middleware.auth import current_user
from app.models import TrainingJob
from app.routes import chat, ml, retail

logger = logging.getLogger(__name__)
PREFIX = "/api/v1"

@asynccontextmanager
async def lifespan(app):
    with Session() as db:
        for job in db.scalars(select(TrainingJob).where(TrainingJob.status.in_(("queued", "running")))):
            job.status, job.completed_at, job.error_message = "failed", now(), "Server restarted during training"
        db.commit()
    yield

def failure(status, message, details=None, headers=None):
    return JSONResponse({"success": False, "data": None, "error": {"message": message, "details": details}},
                        status_code=status, headers=headers)

class Envelope(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        if (request.url.path.startswith(PREFIX + "/") and response.status_code < 400
                and "application/json" in response.headers.get("content-type", "")
                and "content-disposition" not in response.headers):
            raw = b"".join([chunk async for chunk in response.body_iterator])
            return JSONResponse({"success": True, "data": json.loads(raw), "error": None},
                                status_code=response.status_code,
                                headers={key: value for key, value in response.headers.items()
                                         if key not in {"content-length", "content-type"}})
        return response

app = FastAPI(title="Sam's AI", version="0.1.0", lifespan=lifespan)
app.add_middleware(Envelope)
app.add_middleware(CORSMiddleware, allow_origins=[value.strip() for value in
    setting("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")],
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"], allow_headers=["Authorization", "Content-Type"],
    expose_headers=["Content-Disposition"])

@app.exception_handler(HTTPException)
def http_error(request, exc):
    return failure(exc.status_code, str(exc.detail), headers=exc.headers)

@app.exception_handler(RequestValidationError)
def validation_error(request, exc):
    details = [{"field": ".".join(map(str, error["loc"])), "type": error["type"]}
               for error in exc.errors()]
    return failure(422, "Request validation failed", details)

@app.exception_handler(ValueError)
def invalid_data(request, exc):
    return failure(422, str(exc))

@app.exception_handler(IntegrityError)
def conflict(request, exc):
    return failure(409, "Record conflicts with existing data or is referenced by another record")

@app.exception_handler(SQLAlchemyError)
def database_error(request, exc):
    logger.warning("Database request failed (%s)", type(exc).__name__)
    return failure(503, "Database unavailable")

@app.exception_handler(Exception)
def server_error(request, exc):
    logger.error("Request failed (%s)", type(exc).__name__)
    return failure(500, "Unexpected server error")

@app.get(PREFIX + "/health", tags=["System"])
def health():
    return {"status": "ok"}

@app.get(PREFIX + "/system/database-status", dependencies=[Depends(current_user)], tags=["System"])
def database_status():
    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
    return {"connected": True, "engine": engine.dialect.name}

@app.get(PREFIX + "/system/ai-status", tags=["System"])
def ai(verify: bool = False, user=Depends(current_user)):
    if verify:
        if user.role != "admin":
            raise HTTPException(403, "Administrator access required")
        return check_connection()
    return ai_status() | {"connection": "not checked"}

@app.get(PREFIX + "/system/status", dependencies=[Depends(current_user)], tags=["System"])
def status():
    return {"api": health(), "database": database_status(), "ai": ai_status(), "timezone": "Asia/Ho_Chi_Minh",
            "currency": "VND", "version": app.version}

for router in (retail.auth, retail.router, ml.router, chat.router):
    app.include_router(router, prefix=PREFIX)
