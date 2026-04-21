# app/auth/service.py
from fastapi import HTTPException, status, Request
from app.db.mongodb import db
from app.core.security import hash_password, verify_password
from app.core.jwt import create_access_token, create_refresh_token, verify_token
from app.auth.blacklist import TokenBlacklist
from app.utils.email import EmailService
from bson import ObjectId
from datetime import datetime, timezone, timedelta
import secrets
from typing import Optional
from app.core.logging import DatabaseLogHandler


class AuthService:
    
    @staticmethod
    async def register_user(user_data: dict):
        """Register a new user with email verification"""
        # Check if user exists
        existing_user = await db.get_collection("users").find_one(
            {"email": user_data["email"]}
        )
        
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Generate verification token
        verification_token = secrets.token_urlsafe(32)
        verification_expires = datetime.now(timezone.utc) + timedelta(days=1)
        
        # Hash password and create user
        user_data["password"] = hash_password(user_data["password"])
        user_data["role"] = "user"
        user_data["status"] = "active"
        user_data["is_verified"] = False
        user_data["verification_token"] = verification_token
        user_data["verification_token_expires"] = verification_expires
        user_data["created_at"] = datetime.now(timezone.utc)
        user_data["updated_at"] = datetime.now(timezone.utc)
        
        result = await db.get_collection("users").insert_one(user_data)
        
        # Create tokens
        token_data = {"user_id": str(result.inserted_id), "email": user_data["email"]}
        access_token, access_jti = create_access_token(token_data)
        refresh_token, refresh_jti = create_refresh_token(token_data)
        
        # Store refresh token info
        await db.get_collection("user_tokens").insert_one({
            "user_id": str(result.inserted_id),
            "refresh_jti": refresh_jti,
            "created_at": datetime.now(timezone.utc),
            "expires_at": datetime.now(timezone.utc) + timedelta(days=7)
        })
        
        # Send verification email
        await EmailService.send_verification_email(user_data["email"], verification_token)
        
        # Log registration
        await DatabaseLogHandler.log_to_db(
            level="INFO",
            message=f"New user registered: {user_data['email']}",
            user_id=str(result.inserted_id),
            action="user_register",
            details={"email": user_data["email"]}
        )
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user_id": str(result.inserted_id),
            "email": user_data["email"],
            "role": "user",
            "message": "Registration successful. Please check your email for verification."
        }
    
    @staticmethod
    async def login_user(email: str, password: str):
        """Login user and return tokens"""
        # Find user
        user = await db.get_collection("users").find_one({"email": email})
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Check account status
        if user.get("status") != "active":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Account is {user.get('status')}. Please contact support."
            )
        
        # Check if email is verified
        if not user.get("is_verified", False):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Please verify your email before logging in"
            )
        
        # Verify password
        if not verify_password(password, user["password"]):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Update last login
        await db.get_collection("users").update_one(
            {"_id": user["_id"]},
            {"$set": {"last_login": datetime.now(timezone.utc)}}
        )
        
        # Create tokens
        token_data = {"user_id": str(user["_id"]), "email": user["email"]}
        access_token, access_jti = create_access_token(token_data)
        refresh_token, refresh_jti = create_refresh_token(token_data)
        
        # Log successful login
        await DatabaseLogHandler.log_to_db(
            level="INFO",
            message=f"User logged in: {email}",
            user_id=str(user["_id"]),
            action="user_login",
            details={"email": email}
        )
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user_id": str(user["_id"]),
            "email": user["email"],
            "role": user.get("role", "user")
        }
    
    @staticmethod
    async def verify_email(token: str):
        """Verify user email"""
        user = await db.get_collection("users").find_one({
            "verification_token": token,
            "verification_token_expires": {"$gt": datetime.now(timezone.utc)}
        })
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired verification token"
            )
        
        # Update user as verified
        await db.get_collection("users").update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "is_verified": True,
                    "verified_at": datetime.now(timezone.utc)
                },
                "$unset": {
                    "verification_token": "",
                    "verification_token_expires": ""
                }
            }
        )
        
        # Send welcome email
        await EmailService.send_welcome_email(
            user["email"], 
            user.get("full_name", "User")
        )
        
        # Log email verification
        await DatabaseLogHandler.log_to_db(
            level="INFO",
            message=f"User verified email: {user['email']}",
            user_id=str(user["_id"]),
            action="email_verified",
            details={"email": user["email"]}
        )
        
        return {"message": "Email verified successfully"}
    
    @staticmethod
    async def resend_verification_email(email: str):
        """Resend verification email"""
        user = await db.get_collection("users").find_one({"email": email})
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        if user.get("is_verified"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already verified"
            )
        
        # Generate new token
        verification_token = secrets.token_urlsafe(32)
        verification_expires = datetime.now(timezone.utc) + timedelta(days=1)
        
        await db.get_collection("users").update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "verification_token": verification_token,
                    "verification_token_expires": verification_expires
                }
            }
        )
        
        # Send verification email
        await EmailService.send_verification_email(email, verification_token)
        
        # Log resend
        await DatabaseLogHandler.log_to_db(
            level="INFO",
            message=f"Resent verification email to: {email}",
            user_id=str(user["_id"]),
            action="resend_verification",
            details={"email": email}
        )
        
        return {"message": "Verification email sent successfully"}
    
    @staticmethod
    async def forgot_password(email: str):
        """Send password reset email"""
        user = await db.get_collection("users").find_one({"email": email})
        
        if not user:
            # Don't reveal if user exists for security
            return {"message": "If your email is registered, you will receive a reset link"}
        
        # Generate reset token
        reset_token = secrets.token_urlsafe(32)
        reset_expires = datetime.now(timezone.utc) + timedelta(hours=1)
        
        await db.get_collection("users").update_one(
            {"_id": user["_id"]},
            {
                "$set": {
                    "reset_password_token": reset_token,
                    "reset_password_expires": reset_expires
                }
            }
        )
        
        # Send password reset email
        await EmailService.send_password_reset_email(email, reset_token)
        
        # Log password reset request
        await DatabaseLogHandler.log_to_db(
            level="INFO",
            message=f"Password reset requested for: {email}",
            user_id=str(user["_id"]),
            action="forgot_password",
            details={"email": email}
        )
        
        return {"message": "If your email is registered, you will receive a reset link"}
    
    @staticmethod
    async def reset_password(token: str, new_password: str):
        """Reset password with token"""
        user = await db.get_collection("users").find_one({
            "reset_password_token": token,
            "reset_password_expires": {"$gt": datetime.now(timezone.utc)}
        })
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired reset token"
            )
        
        # Hash new password
        hashed_password = hash_password(new_password)
        
        await db.get_collection("users").update_one(
            {"_id": user["_id"]},
            {
                "$set": {"password": hashed_password},
                "$unset": {
                    "reset_password_token": "",
                    "reset_password_expires": ""
                }
            }
        )
        
        # Log password reset
        await DatabaseLogHandler.log_to_db(
            level="INFO",
            message=f"Password reset for user: {user['email']}",
            user_id=str(user["_id"]),
            action="reset_password",
            details={"email": user["email"]}
        )
        
        return {"message": "Password reset successfully"}
    
    @staticmethod
    async def refresh_access_token(refresh_token: str):
        """Generate new access token from refresh token"""
        # Check if refresh token is revoked
        if await TokenBlacklist.is_revoked(refresh_token):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has been revoked"
            )
        
        payload = verify_token(refresh_token)
        
        if not payload or payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
        
        # Create new access token
        new_access_token, new_jti = create_access_token({
            "user_id": payload["user_id"],
            "email": payload["email"]
        })
        
        # Log token refresh
        await DatabaseLogHandler.log_to_db(
            level="INFO",
            message=f"Token refreshed for user: {payload['email']}",
            user_id=payload["user_id"],
            action="token_refresh",
            details={"email": payload["email"]}
        )
        
        return {"access_token": new_access_token, "token_type": "bearer"}
    
    @staticmethod
    async def logout_user(request: Request, refresh_token: str = None):
        """Logout user by revoking tokens"""
        user_id = None
        if hasattr(request.state, 'user_id'):
            user_id = request.state.user_id
        
        # Revoke current access token
        if hasattr(request.state, 'token'):
            await TokenBlacklist.revoke_token(request.state.token, "access")
        
        # Revoke refresh token if provided
        if refresh_token:
            await TokenBlacklist.revoke_token(refresh_token, "refresh")
        
        # Log logout
        if user_id:
            await DatabaseLogHandler.log_to_db(
                level="INFO",
                message=f"User logged out",
                user_id=user_id,
                action="user_logout",
                details={}
            )
        
        return {"message": "Successfully logged out"}
    
    @staticmethod
    async def logout_all_devices(user_id: str):
        """Logout from all devices"""
        # Delete all user tokens
        await db.get_collection("user_tokens").delete_many({"user_id": user_id})
        
        # Log logout all devices
        await DatabaseLogHandler.log_to_db(
            level="INFO",
            message=f"User logged out from all devices",
            user_id=user_id,
            action="logout_all_devices",
            details={}
        )
        
        return {"message": "Logged out from all devices"}