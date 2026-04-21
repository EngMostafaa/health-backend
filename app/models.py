from pydantic import BaseModel

class Exercise(BaseModel):
    name: str
    reps: int
    sets: int
    difficulty: str