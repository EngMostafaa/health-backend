# app/models/user.py
from datetime import datetime
from typing import Optional, Literal, List
from pydantic import BaseModel, Field
from bson import ObjectId

UserRole = Literal["admin", "user", "moderator"]
UserStatus = Literal["active", "suspended", "banned"]

class PyObjectId(ObjectId):
    @classmethod
    def __get_validators__(cls):
        yield cls.validate
    
    @classmethod
    def validate(cls, v):
        if not ObjectId.is_valid(v):
            raise ValueError("Invalid objectid")
        return ObjectId(v)
    
    @classmethod
    def __modify_schema__(cls, field_schema):
        field_schema.update(type="string")

class UserModel(BaseModel):
    id: Optional[PyObjectId] = Field(alias="_id", default=None)
    email: str
    password: str
    role: UserRole = "user"
    status: UserStatus = "active"
    full_name: Optional[str] = None
    age: Optional[int] = None
    weight: Optional[float] = None
    height: Optional[float] = None
    is_verified: bool = False
    verification_token: Optional[str] = None
    verification_token_expires: Optional[datetime] = None
    reset_password_token: Optional[str] = None
    reset_password_expires: Optional[datetime] = None
    permissions: Optional[List[str]] = None  # Custom permissions override
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    last_login: Optional[datetime] = None
    created_by: Optional[str] = None  # Which admin created this user
    
    class Config:
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}