from datetime import datetime, timezone
from app.db.mongodb import db
from app.core.jwt import verify_token, get_token_expiry

class TokenBlacklist:
    
    @staticmethod
    async def revoke_token(token: str, token_type: str = "access"):
        """Add token to blacklist"""
        payload = verify_token(token)
        if not payload:
            return False
        
        jti = payload.get("jti")
        expires_at = get_token_expiry(token)
        
        if not expires_at:
            return False
        
        # Store in blacklist
        await db.get_collection("blacklisted_tokens").insert_one({
            "jti": jti,
            "token_type": token_type,
            "expires_at": expires_at,
            "revoked_at": datetime.now(timezone.utc)
        })
        return True
    
    @staticmethod
    async def is_revoked(token: str) -> bool:
        """Check if token is revoked"""
        payload = verify_token(token)
        if not payload:
            return True
        
        jti = payload.get("jti")
        if not jti:
            return True
        
        # Check if token exists in blacklist
        revoked_token = await db.get_collection("blacklisted_tokens").find_one({"jti": jti})
        return revoked_token is not None
    
    @staticmethod
    async def revoke_all_user_tokens(user_id: str):
        """Revoke all tokens for a user (logout from all devices)"""
        # This requires storing user_id in tokens
        # For now, we'll implement when we add user_id to token payload
        pass