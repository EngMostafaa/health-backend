# app/routes/admin.py
from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import List, Optional
from datetime import datetime, timezone, timedelta
from bson import ObjectId
from app.auth.deps import get_current_admin, get_current_moderator
from app.db.mongodb import db
from app.core.permissions import require_permission, Permission
from app.schemas.user import UserResponse, UserUpdate
from app.core.security import hash_password
from app.core.decorators import log_admin_action
from app.core.logging import DatabaseLogHandler

router = APIRouter(prefix="/admin", tags=["Admin"])

# ============ User Management ============

@router.get("/users")
async def get_all_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    role: Optional[str] = None,
    status: Optional[str] = None,
    search: Optional[str] = None,
    current_user: dict = Depends(require_permission([Permission.ADMIN_USERS_READ]))
):
    """Get all users (Admin only)"""
    query = {}
    
    if role:
        query["role"] = role
    if status:
        query["status"] = status
    if search:
        query["$or"] = [
            {"email": {"$regex": search, "$options": "i"}},
            {"full_name": {"$regex": search, "$options": "i"}}
        ]
    
    cursor = db.get_collection("users").find(query).skip(skip).limit(limit)
    users = await cursor.to_list(length=limit)
    
    # Remove password from response
    for user in users:
        user["_id"] = str(user["_id"])
        user.pop("password", None)
        user.pop("verification_token", None)
        user.pop("reset_password_token", None)
    
    total = await db.get_collection("users").count_documents(query)
    
    return {
        "users": users,
        "total": total,
        "skip": skip,
        "limit": limit
    }

@router.get("/users/{user_id}")
async def get_user_by_id(
    user_id: str,
    current_user: dict = Depends(require_permission([Permission.ADMIN_USERS_READ]))
):
    """Get user by ID (Admin only)"""
    try:
        user = await db.get_collection("users").find_one({"_id": ObjectId(user_id)})
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Remove sensitive data
        user["_id"] = str(user["_id"])
        user.pop("password", None)
        user.pop("verification_token", None)
        user.pop("reset_password_token", None)
        
        return user
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID"
        )

@router.put("/users/{user_id}/role")
@log_admin_action("update_user_role")
async def update_user_role(
    user_id: str,
    role: str,
    current_user: dict = Depends(require_permission([Permission.ADMIN_ROLES_MANAGE]))
):
    """Update user role (Admin only)"""
    valid_roles = ["user", "moderator", "admin"]
    
    if role not in valid_roles:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role. Must be one of: {valid_roles}"
        )
    
    # Don't allow demoting yourself
    if user_id == current_user["_id"] and role != current_user["role"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot change your own role"
        )
    
    try:
        result = await db.get_collection("users").update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "role": role,
                    "updated_at": datetime.now(timezone.utc)
                }
            }
        )
        
        if result.modified_count == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found or role unchanged"
            )
        
        # Log the action
        await DatabaseLogHandler.log_to_db(
            level="INFO",
            message=f"Admin {current_user['email']} changed role of user {user_id} to {role}",
            user_id=current_user["_id"],
            action="update_user_role",
            details={"target_user": user_id, "new_role": role}
        )
        
        return {"message": f"User role updated to {role}"}
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID"
        )

@router.put("/users/{user_id}/status")
@log_admin_action("update_user_status")
async def update_user_status(
    user_id: str,
    status: str,
    current_user: dict = Depends(require_permission([Permission.USER_SUSPEND]))
):
    """Update user status (suspend/activate/ban)"""
    valid_statuses = ["active", "suspended", "banned"]
    
    if status not in valid_statuses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status. Must be one of: {valid_statuses}"
        )
    
    # Don't allow modifying yourself
    if user_id == current_user["_id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot modify your own status"
        )
    
    try:
        result = await db.get_collection("users").update_one(
            {"_id": ObjectId(user_id)},
            {
                "$set": {
                    "status": status,
                    "updated_at": datetime.now(timezone.utc)
                }
            }
        )
        
        if result.modified_count == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Log the action
        await DatabaseLogHandler.log_to_db(
            level="INFO",
            message=f"Admin {current_user['email']} changed status of user {user_id} to {status}",
            user_id=current_user["_id"],
            action="update_user_status",
            details={"target_user": user_id, "new_status": status}
        )
        
        return {"message": f"User status updated to {status}"}
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID"
        )

@router.delete("/users/{user_id}")
@log_admin_action("delete_user")
async def delete_user(
    user_id: str,
    current_user: dict = Depends(require_permission([Permission.USER_DELETE]))
):
    """Delete user (Admin only)"""
    # Don't allow deleting yourself
    if user_id == current_user["_id"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot delete your own account"
        )
    
    try:
        # Get user info before deletion for logging
        user_to_delete = await db.get_collection("users").find_one({"_id": ObjectId(user_id)})
        
        # Delete user
        result = await db.get_collection("users").delete_one({"_id": ObjectId(user_id)})
        
        if result.deleted_count == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Delete user's exercises
        await db.get_collection("exercises").delete_many({"user_id": user_id})
        
        # Delete user's progress
        await db.get_collection("progress").delete_many({"user_id": user_id})
        
        # Revoke all user tokens
        await db.get_collection("user_tokens").delete_many({"user_id": user_id})
        
        # Log the action
        await DatabaseLogHandler.log_to_db(
            level="INFO",
            message=f"Admin {current_user['email']} deleted user {user_to_delete.get('email')}",
            user_id=current_user["_id"],
            action="delete_user",
            details={"deleted_user_id": user_id, "deleted_user_email": user_to_delete.get("email")}
        )
        
        return {"message": "User deleted successfully"}
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID"
        )

@router.post("/users")
@log_admin_action("create_user")
async def create_user_by_admin(
    user_data: dict,
    current_user: dict = Depends(require_permission([Permission.USER_CREATE]))
):
    """Create a new user (Admin only)"""
    # Check if user exists
    existing_user = await db.get_collection("users").find_one(
        {"email": user_data["email"]}
    )
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Hash password
    hashed_password = hash_password(user_data["password"])
    
    # Create user
    new_user = {
        "email": user_data["email"],
        "password": hashed_password,
        "role": user_data.get("role", "user"),
        "status": "active",
        "is_verified": True,  # Admin-created users are pre-verified
        "full_name": user_data.get("full_name"),
        "age": user_data.get("age"),
        "weight": user_data.get("weight"),
        "height": user_data.get("height"),
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc),
        "created_by": current_user["_id"]
    }
    
    result = await db.get_collection("users").insert_one(new_user)
    
    # Log the action
    await DatabaseLogHandler.log_to_db(
        level="INFO",
        message=f"Admin {current_user['email']} created user {user_data['email']}",
        user_id=current_user["_id"],
        action="create_user",
        details={"new_user_email": user_data["email"], "new_user_role": user_data.get("role", "user")}
    )
    
    return {
        "message": "User created successfully",
        "user_id": str(result.inserted_id),
        "email": user_data["email"]
    }

# ============ System Stats ============

@router.get("/stats")
async def get_system_stats(
    current_user: dict = Depends(require_permission([Permission.STATS_READ_ALL]))
):
    """Get system statistics (Admin only)"""
    
    # User stats
    total_users = await db.get_collection("users").count_documents({})
    active_users = await db.get_collection("users").count_documents({"status": "active"})
    verified_users = await db.get_collection("users").count_documents({"is_verified": True})
    
    # Role distribution
    admins = await db.get_collection("users").count_documents({"role": "admin"})
    moderators = await db.get_collection("users").count_documents({"role": "moderator"})
    regular_users = await db.get_collection("users").count_documents({"role": "user"})
    
    # Exercise stats
    total_exercises = await db.get_collection("exercises").count_documents({})
    
    # Progress stats
    total_progress = await db.get_collection("progress").count_documents({})
    
    # Recent signups (last 7 days)
    week_ago = datetime.now(timezone.utc) - timedelta(days=7)
    recent_signups = await db.get_collection("users").count_documents({
        "created_at": {"$gte": week_ago}
    })
    
    return {
        "users": {
            "total": total_users,
            "active": active_users,
            "verified": verified_users,
            "recent_signups_7d": recent_signups,
            "roles": {
                "admin": admins,
                "moderator": moderators,
                "user": regular_users
            }
        },
        "exercises": {
            "total": total_exercises
        },
        "progress": {
            "total": total_progress
        }
    }

@router.get("/stats/users/{user_id}")
async def get_user_stats(
    user_id: str,
    current_user: dict = Depends(require_permission([Permission.STATS_READ_ALL]))
):
    """Get detailed stats for a specific user (Admin only)"""
    try:
        user = await db.get_collection("users").find_one({"_id": ObjectId(user_id)})
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # Get user's exercises
        exercises_count = await db.get_collection("exercises").count_documents({"user_id": user_id})
        
        # Get user's progress
        progress_count = await db.get_collection("progress").count_documents({"user_id": user_id})
        
        # Get last login
        last_login = user.get("last_login")
        
        return {
            "user_id": user_id,
            "email": user["email"],
            "role": user["role"],
            "status": user["status"],
            "is_verified": user.get("is_verified", False),
            "created_at": user["created_at"],
            "last_login": last_login,
            "stats": {
                "exercises_created": exercises_count,
                "progress_entries": progress_count
            }
        }
    except:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid user ID"
        )