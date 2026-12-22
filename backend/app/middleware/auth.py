import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import setting
from app.database import session
from app.models import User

hasher = PasswordHasher()
secret = setting("JWT_SECRET_KEY") or secrets.token_urlsafe(48)
algorithm = setting("JWT_ALGORITHM", "HS256")
bearer = HTTPBearer()

def verify(encoded, password):
    try:
        return hasher.verify(encoded, password)
    except VerificationError:
        return False

def token_for(user):
    expires = datetime.now(timezone.utc) + timedelta(minutes=int(setting("ACCESS_TOKEN_EXPIRE_MINUTES", "60")))
    return jwt.encode({"sub": str(user.id), "ver": user.token_version, "exp": expires}, secret, algorithm)

def current_user(credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer)], db=Depends(session)):
    try:
        claims = jwt.decode(credentials.credentials, secret, algorithms=[algorithm],
                            options={"require": ["exp", "sub", "ver"]})
        user = db.get(User, int(claims["sub"]))
        if user and user.token_version == claims["ver"]:
            return user
    except (ValueError, jwt.InvalidTokenError):
        pass
    raise HTTPException(401, "Invalid or expired session", headers={"WWW-Authenticate": "Bearer"})

def admin(user=Depends(current_user)):
    if user.role != "admin":
        raise HTTPException(403, "Administrator access required")
    return user
