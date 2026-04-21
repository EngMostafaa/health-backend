from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from typing import Dict, Any, Optional
from app.core.config import settings

def create_access_token(data: Dict[str, Any]) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    to_encode.update({"exp": expire, "type": "access"})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)

# app/core/jwt.py
import secrets
from datetime import datetime, timedelta, timezone
from jose import JWTError, jwt
from typing import Dict, Any, Optional
from app.core.config import settings

def generate_jti() -> str:
    """Generate unique token ID"""
    return secrets.token_urlsafe(16)

def create_access_token(data: Dict[str, Any]) -> tuple[str, str]:
    """Create JWT access token with jti"""
    jti = generate_jti()
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.access_token_expire_minutes)
    to_encode.update({
        "exp": expire,
        "type": "access",
        "jti": jti
    })
    token = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return token, jti

def create_refresh_token(data: Dict[str, Any]) -> tuple[str, str]:
    """Create JWT refresh token with jti"""
    jti = generate_jti()
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_expire_days)
    to_encode.update({
        "exp": expire,
        "type": "refresh",
        "jti": jti
    })
    token = jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)
    return token, jti

def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """Verify JWT token and return payload"""
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        return payload
    except JWTError as e:
        print(f"Token verification failed: {e}")
        return None

def get_token_expiry(token: str) -> Optional[datetime]:
    """Get token expiry datetime"""
    payload = verify_token(token)
    if payload and "exp" in payload:
        return datetime.fromtimestamp(payload["exp"], tz=timezone.utc)
    return None

def get_token_jti(token: str) -> Optional[str]:
    """Get token JTI (unique ID)"""
    payload = verify_token(token)
    if payload and "jti" in payload:
        return payload["jti"]
    return None

def get_token_type(token: str) -> Optional[str]:
    """Get token type (access or refresh)"""
    payload = verify_token(token)
    if payload and "type" in payload:
        return payload["type"]
    return None