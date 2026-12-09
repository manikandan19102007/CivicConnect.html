"""Password hashing, JWT authentication, RBAC guards, and AI rate limiting."""

from collections import defaultdict
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets
import time
from typing import Dict, List, Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session

from backend.config import get_settings
from database.database import get_db
from database.models import AuditLog, User


settings = get_settings()
bearer_scheme = HTTPBearer(auto_error=False)

# In-memory sliding-window rate limiter for AI endpoints
_ai_rate_buckets: Dict[str, List[float]] = defaultdict(list)


def hash_password(password: str) -> str:
    """Hash password with PBKDF2-HMAC-SHA256 and per-user random salt."""
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 300_000)
    return f"pbkdf2_sha256$300000${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Constant-time verification of PBKDF2 password hash."""
    try:
        scheme, iter_str, salt, expected_hex = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            int(iter_str),
        )
        return hmac.compare_digest(dk.hex(), expected_hex)
    except Exception:
        return False


def create_access_token(user: User) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.access_token_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired. Please sign in again.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token.")


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    if not credentials or not credentials.credentials:
        return None
    payload = decode_access_token(credentials.credentials)
    user_id = int(payload.get("sub", 0))
    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
    return user


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    payload = decode_access_token(credentials.credentials)
    user_id = int(payload.get("sub", 0))
    user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User account not found or inactive.")
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Administrator privileges required.")
    return current_user


def enforce_ai_rate_limit(request: Request, user: Optional[User] = None) -> None:
    """Sliding-window rate limiter protecting AI endpoints from abuse."""
    key = f"user:{user.id}" if user else f"ip:{request.client.host if request.client else 'local'}"
    now = time.time()
    window_start = now - 60.0
    bucket = [ts for ts in _ai_rate_buckets[key] if ts > window_start]
    if len(bucket) >= settings.ai_rate_limit_per_minute:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="AI rate limit reached. Please wait a minute before sending more requests.",
        )
    bucket.append(now)
    _ai_rate_buckets[key] = bucket


def write_audit_log(
    db: Session,
    action: str,
    target: str = "",
    details: str = "",
    actor: Optional[User] = None,
    request: Optional[Request] = None,
) -> None:
    ip = request.client.host if (request and request.client) else ""
    log = AuditLog(
        actor_user_id=actor.id if actor else None,
        actor_email=actor.email if actor else "anonymous",
        action=action,
        target=target,
        details=details,
        ip_address=ip,
    )
    db.add(log)
    db.commit()
