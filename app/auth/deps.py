# app/auth/deps.py
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.jwt import verify_token
from app.db.mongodb import db
from app.auth.blacklist import TokenBlacklist
from app.core.permissions import has_permission, Permission
from bson import ObjectId
from typing import Optional, List

security = HTTPBearer()

async def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """Get current user from JWT token with blacklist check"""
    token = credentials.credentials
    
    # Check if token is revoked
    if await TokenBlacklist.is_revoked(token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    payload = verify_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Check token type
    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type. Use access token.",
        )
    
    # Get user from database
    user = await db.get_collection("users").find_one({"_id": ObjectId(payload.get("user_id"))})
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    
    # Check if user is active
    if user.get("status") != "active":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Account is {user.get('status')}. Please contact support.",
        )
    
    # Add token info to request state for logout
    request.state.token = token
    request.state.token_jti = payload.get("jti")
    request.state.user_id = str(user["_id"])
    
    # Convert ObjectId to string for easier use
    user["_id"] = str(user["_id"])
    
    return user

async def get_current_admin(current_user: dict = Depends(get_current_user)):
    """Check if current user is admin"""
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return current_user

async def get_current_moderator(current_user: dict = Depends(get_current_user)):
    """Check if current user is admin or moderator"""
    role = current_user.get("role")
    if role not in ["admin", "moderator"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Moderator or Admin access required",
        )
    return current_user

async def get_current_user_optional(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
):
    """Get current user if token exists, otherwise return None"""
    if not credentials:
        return None
    try:
        return await get_current_user(credentials)
    except HTTPException:
        return None

def require_permissions(permissions: List[Permission]):
    """Require multiple permissions"""
    async def permission_checker(current_user: dict = Depends(get_current_user)):
        user_role = current_user.get("role", "user")
        user_permissions = current_user.get("permissions", [])
        
        for permission in permissions:
            if not has_permission(user_role, permission, user_permissions):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission denied. Required: {permission.value}"
                )
        return current_user
    return permission_checker