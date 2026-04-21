# app/auth/routes.py
# app/auth/routes.py
from fastapi import APIRouter, Depends, HTTPException, status, Request
from app.schemas.user import UserCreate
from app.schemas.token import LoginRequest, RefreshTokenRequest, LogoutRequest
from app.schemas.response import TokenResponse, UserResponse, MessageResponse, DataResponse
from app.auth.service import AuthService
from app.auth.deps import get_current_user
from app.core.rate_limiter import limiter

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=DataResponse[TokenResponse], status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
async def register(request: Request, user_data: UserCreate):
    """Register a new user"""
    result = await AuthService.register_user(user_data.dict())
    return DataResponse(
        success=True,
        message="Registration successful. Please check your email.",
        data=TokenResponse(**result)
    )

@router.post("/login", response_model=DataResponse[TokenResponse])
@limiter.limit("10/minute")
async def login(request: Request, login_data: LoginRequest):
    """Login user"""
    result = await AuthService.login_user(login_data.email, login_data.password)
    return DataResponse(
        success=True,
        message="Login successful",
        data=TokenResponse(**result)
    )

@router.post("/refresh", response_model=DataResponse[dict])
@limiter.limit("20/minute")
async def refresh_token(request: Request, refresh_data: RefreshTokenRequest):
    """Refresh access token"""
    result = await AuthService.refresh_access_token(refresh_data.refresh_token)
    return DataResponse(
        success=True,
        message="Token refreshed successfully",
        data=result
    )

@router.post("/logout", response_model=MessageResponse)
async def logout(
    request: Request,
    logout_data: LogoutRequest = None,
    current_user: dict = Depends(get_current_user)
):
    """Logout user"""
    refresh_token = logout_data.refresh_token if logout_data else None
    result = await AuthService.logout_user(request, refresh_token)
    return MessageResponse(success=True, message=result["message"])

@router.post("/logout-all", response_model=MessageResponse)
async def logout_all_devices(current_user: dict = Depends(get_current_user)):
    """Logout from all devices"""
    result = await AuthService.logout_all_devices(str(current_user["_id"]))
    return MessageResponse(success=True, message=result["message"])

@router.get("/me", response_model=DataResponse[UserResponse])
async def get_me(current_user: dict = Depends(get_current_user)):
    """Get current user profile"""
    return DataResponse(
        success=True,
        data=UserResponse(
            id=str(current_user["_id"]),
            email=current_user["email"],
            role=current_user.get("role", "user"),
            status=current_user.get("status", "active"),
            full_name=current_user.get("full_name"),
            age=current_user.get("age"),
            weight=current_user.get("weight"),
            height=current_user.get("height"),
            is_verified=current_user.get("is_verified", False),
            created_at=current_user["created_at"],
            last_login=current_user.get("last_login")
        )
    )