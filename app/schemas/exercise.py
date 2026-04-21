# app/schemas/exercise.py
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime

Difficulty = Literal["easy", "medium", "hard"]

class ExerciseCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    reps: int = Field(..., ge=1, le=1000)
    sets: int = Field(..., ge=1, le=100)
    duration_minutes: Optional[int] = Field(None, ge=1, le=480)
    difficulty: Difficulty = "medium"
    calories_burned: Optional[int] = Field(None, ge=0, le=5000)

class ExerciseUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    reps: Optional[int] = Field(None, ge=1, le=1000)
    sets: Optional[int] = Field(None, ge=1, le=100)
    duration_minutes: Optional[int] = Field(None, ge=1, le=480)
    difficulty: Optional[Difficulty] = None
    calories_burned: Optional[int] = Field(None, ge=0, le=5000)

class ExerciseResponse(BaseModel):
    id: str
    user_id: str
    name: str
    description: Optional[str]
    reps: int
    sets: int
    duration_minutes: Optional[int]
    difficulty: str
    calories_burned: Optional[int]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True