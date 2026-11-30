"""
Authentication and Cryptographic Utilities
Provides PBKDF2 password hashing, signed JWT tokens, and user resolution.
"""

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Optional

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from .database import get_db
from .models import User, UserGoals

JWT_SECRET = "infosys-springboard-attention-system-secret-2026"
JWT_ALGORITHM = "HS256"
TOKEN_EXPIRE_SECONDS = 7 * 24 * 3600  # 7 days


def hash_password(password: str) -> str:
    """Hashes a password using PBKDF2-HMAC-SHA256 with a unique 128-bit salt."""
    salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt), 100000)
    return f"{salt}:{key.hex()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plain password against the stored salt:hash string."""
    try:
        if not hashed_password or ":" not in hashed_password:
            return False
        salt, key_hex = hashed_password.split(":", 1)
        key = hashlib.pbkdf2_hmac("sha256", plain_password.encode("utf-8"), bytes.fromhex(salt), 100000)
        return secrets.compare_digest(key.hex(), key_hex)
    except Exception:
        return False


def create_access_token(user_id: int, username: str) -> str:
    """Creates a signed JWT string (header.payload.signature) valid for 7 days."""
    now = int(time.time())
    header = {"alg": JWT_ALGORITHM, "typ": "JWT"}
    payload = {
        "sub": username,
        "user_id": user_id,
        "iat": now,
        "exp": now + TOKEN_EXPIRE_SECONDS
    }

    hdr_b64 = base64.urlsafe_b64encode(json.dumps(header).encode("utf-8")).rstrip(b"=").decode("utf-8")
    pay_b64 = base64.urlsafe_b64encode(json.dumps(payload).encode("utf-8")).rstrip(b"=").decode("utf-8")
    msg = f"{hdr_b64}.{pay_b64}".encode("utf-8")
    sig = base64.urlsafe_b64encode(hmac.new(JWT_SECRET.encode("utf-8"), msg, hashlib.sha256).digest()).rstrip(b"=").decode("utf-8")
    return f"{hdr_b64}.{pay_b64}.{sig}"


def decode_access_token(token: str) -> Optional[dict]:
    """Validates the signature and expiration of a JWT token, returning the payload."""
    try:
        parts = token.strip().split(".")
        if len(parts) != 3:
            return None
        hdr_b64, pay_b64, sig = parts
        msg = f"{hdr_b64}.{pay_b64}".encode("utf-8")
        expected_sig = base64.urlsafe_b64encode(hmac.new(JWT_SECRET.encode("utf-8"), msg, hashlib.sha256).digest()).rstrip(b"=").decode("utf-8")
        if not secrets.compare_digest(sig, expected_sig):
            return None

        # Pad base64 payload to multiple of 4
        rem = len(pay_b64) % 4
        if rem > 0:
            pay_b64 += "=" * (4 - rem)
        payload = json.loads(base64.urlsafe_b64decode(pay_b64.encode("utf-8")).decode("utf-8"))

        if payload.get("exp") and int(payload["exp"]) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def get_current_user_optional(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """Extracts current user from Bearer token if provided, otherwise returns None."""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
        data = decode_access_token(token)
        if data and "user_id" in data:
            user = db.query(User).filter(User.id == data["user_id"]).first()
            if user:
                return user
    return None


def get_current_user_required(
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> User:
    """Requires valid Bearer token and returns the authenticated User."""
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Please log in."
        )

    token = authorization[7:].strip()
    data = decode_access_token(token)
    if not data or "user_id" not in data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token."
        )

    user = db.query(User).filter(User.id == data["user_id"]).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Authenticated user account not found."
        )
    return user


def ensure_default_user_and_goals(db: Session) -> User:
    """Ensures at least one default user profile and goal exist for out of the box testing."""
    user = db.query(User).filter(User.username == "abhi").first()
    if not user:
        user = User(
            username="abhi",
            email="abhi@infosys.com",
            hashed_password=hash_password("Infosys123!"),
            full_name="Abhishek Thota",
            bio="Lead Developer for AI Attention Management System Milestone 2",
            role="Full Stack AI Engineer",
            department="Infosys Springboard Batch 2026",
            avatar_url="https://api.dicebear.com/7.x/bottts/svg?seed=Abhishek"
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    goals = db.query(UserGoals).filter(UserGoals.user_id == user.id).first()
    if not goals:
        goals = UserGoals(
            user_id=user.id,
            daily_focus_hours=5.0,
            daily_distraction_cap_minutes=40,
            target_focus_score=88,
            pomodoro_work_minutes=25,
            pomodoro_break_minutes=5
        )
        db.add(goals)
        db.commit()

    return user
