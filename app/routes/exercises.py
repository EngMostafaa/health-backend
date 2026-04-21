# app/routes/exercises.py
from fastapi import APIRouter, Depends, Request, Query, status
from typing import List, Optional
from app.schemas.exercise import ExerciseCreate, ExerciseUpdate
from app.schemas.response import DataResponse, ListResponse, MessageResponse, ExerciseResponse
from app.services.exercise_service import ExerciseService
from app.auth.deps import get_current_user
from app.core.rate_limiter import limiter

router = APIRouter(prefix="/exercises", tags=["Exercises"])

@router.post("/", response_model=DataResponse[ExerciseResponse], status_code=status.HTTP_201_CREATED)
@limiter.limit("30/minute")
async def create_exercise(
    request: Request,
    exercise_data: ExerciseCreate,
    current_user: dict = Depends(get_current_user)
):
    """Create a new exercise"""
    result = await ExerciseService.create_exercise(
        user_id=str(current_user["_id"]),
        exercise_data=exercise_data.dict()
    )
    return DataResponse(
        success=True,
        message="Exercise created successfully",
        data=ExerciseResponse(**result)
    )

@router.get("/", response_model=ListResponse[ExerciseResponse])
@limiter.limit("100/minute")
async def get_exercises(
    request: Request,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    difficulty: Optional[str] = None,
    current_user: dict = Depends(get_current_user)
):
    """Get all exercises for current user"""
    exercises = await ExerciseService.get_user_exercises(
        user_id=str(current_user["_id"]),
        skip=skip,
        limit=limit,
        difficulty=difficulty
    )
    return ListResponse(
        success=True,
        data=[ExerciseResponse(**ex) for ex in exercises],
        total=len(exercises),
        skip=skip,
        limit=limit
    )

@router.get("/{exercise_id}", response_model=DataResponse[ExerciseResponse])
async def get_exercise(
    exercise_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Get a specific exercise by ID"""
    exercise = await ExerciseService.get_exercise_by_id(
        exercise_id=exercise_id,
        user_id=str(current_user["_id"])
    )
    return DataResponse(
        success=True,
        data=ExerciseResponse(**exercise)
    )

@router.put("/{exercise_id}", response_model=MessageResponse)
async def update_exercise(
    exercise_id: str,
    update_data: ExerciseUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update an exercise"""
    update_dict = {k: v for k, v in update_data.dict().items() if v is not None}
    result = await ExerciseService.update_exercise(
        exercise_id=exercise_id,
        user_id=str(current_user["_id"]),
        update_data=update_dict
    )
    return MessageResponse(success=True, message="Exercise updated successfully")

@router.delete("/{exercise_id}", response_model=MessageResponse)
async def delete_exercise(
    exercise_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Delete an exercise"""
    result = await ExerciseService.delete_exercise(
        exercise_id=exercise_id,
        user_id=str(current_user["_id"])
    )
    return MessageResponse(success=True, message="Exercise deleted successfully")