"""Authentication and authorization utilities.

Passwords are hashed with PBKDF2-HMAC-SHA256 (stdlib only, no extra
dependency). Sessions use opaque bearer tokens; only the SHA-256 hash of
each token is stored server-side, so a database leak cannot be replayed.
"""

from __future__ import annotations

import hashlib
import os
import secrets
from datetime import datetime, timedelta
from typing import Optional

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import AuthSession, User

PBKDF2_ITERATIONS = 260_000
SESSION_HOURS = int(os.environ.get("SESSION_HOURS", "12"))


# ── Password hashing ────────────────────────────────────────────────────

def hash_password(password: str, salt: Optional[str] = None) -> tuple[str, str]:
    """Hash a password. Returns (hash_hex, salt_hex)."""
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), bytes.fromhex(salt), PBKDF2_ITERATIONS
    )
    return digest.hex(), salt


def verify_password(password: str, password_hash: str, salt: str) -> bool:
    """Constant-time password verification."""
    candidate, _ = hash_password(password, salt)
    return secrets.compare_digest(candidate, password_hash)


# ── Session tokens ──────────────────────────────────────────────────────

def _token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_session(db: Session, user: User) -> str:
    """Create a server-side session and return the raw bearer token."""
    token = secrets.token_urlsafe(32)
    db.add(AuthSession(
        token_hash=_token_hash(token),
        user_id=user.id,
        expires_at=datetime.utcnow() + timedelta(hours=SESSION_HOURS),
    ))
    db.commit()
    return token


def revoke_session(db: Session, token: str) -> None:
    session = db.query(AuthSession).filter_by(token_hash=_token_hash(token)).first()
    if session:
        session.revoked = 1
        db.commit()


# ── FastAPI dependencies ───────────────────────────────────────────────

def get_current_user(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the bearer token to an active user; raise 401 otherwise."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = authorization.split(" ", 1)[1].strip()
    session = db.query(AuthSession).filter_by(token_hash=_token_hash(token)).first()
    if (
        session is None
        or session.revoked
        or session.expires_at < datetime.utcnow()
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session",
        )
    user = db.query(User).filter(User.id == session.user_id).first()
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Inactive user")
    return user


def require_role(*roles: str):
    """Dependency factory enforcing one of the given roles."""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires role: {' or '.join(roles)}",
            )
        return user

    return checker


def ensure_own_student_record(user: User, student_id: str) -> None:
    """Prevent IDOR: a student may only access their own records.

    Teachers and admins are allowed to access any record.
    """
    if user.role in ("teacher", "admin"):
        return
    if user.role == "student" and user.student_id == student_id:
        return
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Access to another student's records is not permitted",
    )
