# app/core/permissions.py
from typing import List, Dict, Set
from enum import Enum

class Permission(str, Enum):
    # User permissions
    USER_READ = "user:read"
    USER_CREATE = "user:create"
    USER_UPDATE = "user:update"
    USER_DELETE = "user:delete"
    USER_SUSPEND = "user:suspend"
    
    # Exercise permissions
    EXERCISE_READ = "exercise:read"
    EXERCISE_CREATE = "exercise:create"
    EXERCISE_UPDATE = "exercise:update"
    EXERCISE_DELETE = "exercise:delete"
    EXERCISE_READ_ALL = "exercise:read:all"  # See all users' exercises
    
    # Progress permissions
    PROGRESS_READ = "progress:read"
    PROGRESS_CREATE = "progress:create"
    PROGRESS_UPDATE = "progress:update"
    PROGRESS_DELETE = "progress:delete"
    PROGRESS_READ_ALL = "progress:read:all"
    
    # Admin permissions
    ADMIN_ACCESS = "admin:access"
    ADMIN_USERS_READ = "admin:users:read"
    ADMIN_USERS_MANAGE = "admin:users:manage"
    ADMIN_ROLES_MANAGE = "admin:roles:manage"
    ADMIN_SYSTEM_READ = "admin:system:read"
    ADMIN_SYSTEM_MANAGE = "admin:system:manage"
    
    # Statistics permissions
    STATS_READ = "stats:read"
    STATS_READ_ALL = "stats:read:all"

# Role-based permission mapping
ROLE_PERMISSIONS: Dict[str, Set[str]] = {
    "user": {
        Permission.USER_READ,
        Permission.USER_UPDATE,
        Permission.EXERCISE_READ,
        Permission.EXERCISE_CREATE,
        Permission.EXERCISE_UPDATE,
        Permission.EXERCISE_DELETE,
        Permission.PROGRESS_READ,
        Permission.PROGRESS_CREATE,
        Permission.PROGRESS_UPDATE,
        Permission.PROGRESS_DELETE,
        Permission.STATS_READ,
    },
    "moderator": {
        Permission.USER_READ,
        Permission.USER_UPDATE,
        Permission.EXERCISE_READ,
        Permission.EXERCISE_CREATE,
        Permission.EXERCISE_UPDATE,
        Permission.EXERCISE_DELETE,
        Permission.EXERCISE_READ_ALL,
        Permission.PROGRESS_READ,
        Permission.PROGRESS_CREATE,
        Permission.PROGRESS_UPDATE,
        Permission.PROGRESS_DELETE,
        Permission.PROGRESS_READ_ALL,
        Permission.USER_SUSPEND,
        Permission.STATS_READ,
        Permission.STATS_READ_ALL,
    },
    "admin": {
        # Admin has all permissions
        Permission.USER_READ,
        Permission.USER_CREATE,
        Permission.USER_UPDATE,
        Permission.USER_DELETE,
        Permission.USER_SUSPEND,
        Permission.EXERCISE_READ,
        Permission.EXERCISE_CREATE,
        Permission.EXERCISE_UPDATE,
        Permission.EXERCISE_DELETE,
        Permission.EXERCISE_READ_ALL,
        Permission.PROGRESS_READ,
        Permission.PROGRESS_CREATE,
        Permission.PROGRESS_UPDATE,
        Permission.PROGRESS_DELETE,
        Permission.PROGRESS_READ_ALL,
        Permission.ADMIN_ACCESS,
        Permission.ADMIN_USERS_READ,
        Permission.ADMIN_USERS_MANAGE,
        Permission.ADMIN_ROLES_MANAGE,
        Permission.ADMIN_SYSTEM_READ,
        Permission.ADMIN_SYSTEM_MANAGE,
        Permission.STATS_READ,
        Permission.STATS_READ_ALL,
    }
}

def has_permission(user_role: str, permission: Permission, user_permissions: List[str] = None) -> bool:
    """Check if a user has a specific permission"""
    # Check custom permissions first
    if user_permissions:
        if permission.value in user_permissions:
            return True
    
    # Check role-based permissions
    role_perms = ROLE_PERMISSIONS.get(user_role, set())
    return permission in role_perms

def get_user_permissions(user_role: str, custom_permissions: List[str] = None) -> Set[str]:
    """Get all permissions for a user"""
    permissions = ROLE_PERMISSIONS.get(user_role, set()).copy()
    
    # Add custom permissions
    if custom_permissions:
        permissions.update(custom_permissions)
    
    return permissions

def require_permission(permission: Permission):
    """Decorator to require a specific permission"""
    from fastapi import Depends, HTTPException, status
    from app.auth.deps import get_current_user
    
    async def permission_dependency(current_user: dict = Depends(get_current_user)):
        user_role = current_user.get("role", "user")
        user_permissions = current_user.get("permissions", [])
        
        if not has_permission(user_role, permission, user_permissions):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Permission denied. Required: {permission.value}"
            )
        return current_user
    
    return permission_dependency