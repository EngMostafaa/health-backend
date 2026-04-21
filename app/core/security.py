# app/core/security.py
from passlib.context import CryptContext

# Use a simpler configuration
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12,  # Reasonable default
    bcrypt__ident="2b"  # Use modern bcrypt format
)

def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    # Truncate password if too long (bcrypt limit is 72 bytes)
    if len(password) > 72:
        password = password[:72]
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    # Truncate if needed
    if len(plain_password) > 72:
        plain_password = plain_password[:72]
    return pwd_context.verify(plain_password, hashed_password)