from datetime import datetime
from typing import Optional, Literal
from pydantic import BaseModel, Field
from bson import ObjectId

Difficulty = Literal["easy", "medium", "hard"]

class ExerciseModel(BaseModel):
    id: Optional[ObjectId] = Field(alias="_id", default=None)
    user_id: str
    name: str
    description: Optional[str] = None
    reps: int
    sets: int
    duration_minutes: Optional[int] = None
    difficulty: Difficulty = "medium"
    calories_burned: Optional[int] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
    
    class Config:
        arbitrary_types_allowed = True
        json_encoders = {ObjectId: str}