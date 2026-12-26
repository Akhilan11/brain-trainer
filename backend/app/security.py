"""Passwords (scrypt, stdlib) and sign-in tokens (JWT, HS256)."""
import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from .db import User

_N, _R, _P = 2 ** 14, 8, 1


def hash_password(pw: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(pw.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    return f"scrypt${_N}${_R}${_P}${base64.b64encode(salt).decode()}${base64.b64encode(dk).decode()}"


def verify_password(pw: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, dk = stored.split("$")
        got = hashlib.scrypt(pw.encode(), salt=base64.b64decode(salt), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(got, base64.b64decode(dk))
    except Exception:
        return False


def make_token(user: User, secret: str, days: int) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": str(user.id), "v": user.token_version, "iat": now, "exp": now + timedelta(days=days)},
                      secret, algorithm="HS256")


def get_db(request: Request):
    db: Session = request.app.state.SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _user_from_request(request: Request, db: Session) -> User | None:
    auth = request.headers.get("authorization", "")
    if not auth.lower().startswith("bearer "):
        return None
    try:
        claims = jwt.decode(auth[7:], request.app.state.settings.secret, algorithms=["HS256"])
    except jwt.PyJWTError:
        raise HTTPException(401, "Your sign-in has expired. Please sign in again.")
    user = db.get(User, int(claims.get("sub", 0)))
    if not user or user.token_version != claims.get("v"):
        raise HTTPException(401, "Your sign-in has expired. Please sign in again.")
    return user


def optional_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    return _user_from_request(request, db)


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    user = _user_from_request(request, db)
    if not user:
        raise HTTPException(401, "Sign in first.")
    return user
