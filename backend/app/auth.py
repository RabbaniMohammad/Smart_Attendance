# backend/app/auth.py
import os
from datetime import datetime, timedelta, timezone
from typing import List, Callable
from fastapi import Depends, HTTPException, status
from jose import jwt, JWTError
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.db import get_db
from app import models

# === config (dev-safe defaults) ===
SECRET_KEY = os.getenv("AUTH_SECRET", "dev-secret-change-me")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)

def create_access_token(data: dict, minutes: int = ACCESS_TOKEN_EXPIRE_MINUTES) -> str:
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(db: Session = Depends(get_db), token: str | None = None):
    """
    Read token from Authorization header (Bearer <token>).
    FastAPI injects it via Security in router; to keep it tiny we parse manually here.
    """
    from fastapi import Request
    def _extract(req: Request) -> str:
        auth = req.headers.get("authorization") or req.headers.get("Authorization")
        if not auth or not auth.lower().startswith("bearer "):
            raise HTTPException(status_code=401, detail="Not authenticated")
        return auth.split(" ", 1)[1].strip()
    from fastapi import Request
    req = Request  # type: ignore
    # FastAPI can't inject Request here without signature; do inline in require_role. See below.
    return None  # unused directly

# Dependency factory: require one of the roles
def require_role(allowed: List[str]) -> Callable:
    from fastapi import Request
    def _dep(request: Request, db: Session = Depends(get_db)) -> models.User:
        auth = request.headers.get("authorization") or request.headers.get("Authorization")
        if not auth or not auth.lower().startswith("bearer "):
            raise HTTPException(status_code=401, detail="Not authenticated")
        token = auth.split(" ", 1)[1].strip()
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            username: str = payload.get("sub")
            role: str = payload.get("role")
        except JWTError:
            raise HTTPException(status_code=401, detail="Invalid token")
        user = db.query(models.User).filter(models.User.username == username).first()
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        if role not in allowed:
            raise HTTPException(status_code=403, detail="Forbidden")
        return user
    return _dep
