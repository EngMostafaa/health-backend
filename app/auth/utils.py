from app.core.security import hash_password, verify_password
from app.core.jwt import create_access_token, create_refresh_token

def create_user_tokens(user_id: str, email: str):
    """Create both access and refresh tokens for user"""
    token_data = {"user_id": user_id, "email": email}
    access_token = create_access_token(token_data)
    refresh_token = create_refresh_token(token_data)
    return access_token, refresh_token