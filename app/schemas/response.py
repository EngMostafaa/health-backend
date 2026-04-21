# app/schemas/response.py
from pydantic import BaseModel
from typing import Optional, Generic, TypeVar, List
from datetime import datetime

T = TypeVar('T')

class BaseResponse(BaseModel):
    """Base response model for all endpoints"""
    success: bool = True
    message: Optional[str] = None
    status_code: int = 200

class DataResponse(BaseResponse, Generic[T]):
    """Response model with data"""
    data: Optional[T] = None

class ListResponse(BaseResponse, Generic[T]):
    """Response model for list endpoints"""
    data: List[T]
    total: int
    skip: int = 0
    limit: int = 100

class ErrorResponse(BaseModel):
    """Error response model"""
    success: bool = False
    detail: str
    status_code: int
    timestamp: datetime = datetime.now()

class TokenResponse(BaseModel):
    """Token response model"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user_id: str
    email: str
    role: str

class UserResponse(BaseModel):
    """User response model"""
    id: str
    email: str
    role: str
    status: str
    full_name: Optional[str] = None
    age: Optional[int] = None
    weight: Optional[float] = None
    height: Optional[float] = None
    is_verified: bool
    created_at: datetime
    last_login: Optional[datetime] = None

class ExerciseResponse(BaseModel):
    """Exercise response model"""
    id: str
    user_id: str
    name: str
    description: Optional[str] = None
    reps: int
    sets: int
    duration_minutes: Optional[int] = None
    difficulty: str
    calories_burned: Optional[int] = None
    created_at: datetime
    updated_at: datetime

class MessageResponse(BaseResponse):
    """Simple message response"""
    pass