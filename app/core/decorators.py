# app/core/decorators.py
from functools import wraps
from app.core.logging import DatabaseLogHandler
from datetime import datetime
import inspect

def log_admin_action(action: str):
    """Decorator to log admin actions"""
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Get current user from kwargs or args
            current_user = None
            for arg in args:
                if isinstance(arg, dict) and "email" in arg:
                    current_user = arg
                    break
            
            if "current_user" in kwargs:
                current_user = kwargs["current_user"]
            
            result = await func(*args, **kwargs)
            
            # Log the action
            await DatabaseLogHandler.log_to_db(
                level="INFO",
                message=f"Admin action: {action}",
                user_id=current_user.get("_id") if current_user else None,
                action=action,
                details={
                    "function": func.__name__,
                    "kwargs": {k: str(v) for k, v in kwargs.items() if k != "current_user"}
                }
            )
            
            return result
        return wrapper
    return decorator