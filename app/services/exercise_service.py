from fastapi import HTTPException, status
from app.db.mongodb import db
from bson import ObjectId
from datetime import datetime
from typing import List, Optional

class ExerciseService:
    
    @staticmethod
    async def create_exercise(user_id: str, exercise_data: dict):
        """Create a new exercise"""
        exercise_data["user_id"] = user_id
        exercise_data["created_at"] = datetime.now()
        exercise_data["updated_at"] = datetime.now()
        
        result = await db.get_collection("exercises").insert_one(exercise_data)
        
        return {
            "id": str(result.inserted_id),
            **exercise_data
        }
    
    @staticmethod
    async def get_user_exercises(
        user_id: str, 
        skip: int = 0, 
        limit: int = 100,
        difficulty: Optional[str] = None
    ):
        """Get all exercises for a user with filters"""
        query = {"user_id": user_id}
        
        if difficulty:
            query["difficulty"] = difficulty
        
        cursor = db.get_collection("exercises").find(query).skip(skip).limit(limit)
        exercises = await cursor.to_list(length=limit)
        
        # Convert ObjectId to string
        for exercise in exercises:
            exercise["id"] = str(exercise.pop("_id"))
        
        return exercises
    
    @staticmethod
    async def get_exercise_by_id(exercise_id: str, user_id: str):
        """Get a specific exercise by ID"""
        try:
            exercise = await db.get_collection("exercises").find_one({
                "_id": ObjectId(exercise_id),
                "user_id": user_id
            })
            
            if not exercise:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Exercise not found"
                )
            
            exercise["id"] = str(exercise.pop("_id"))
            return exercise
        except:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid exercise ID"
            )
    
    @staticmethod
    async def update_exercise(exercise_id: str, user_id: str, update_data: dict):
        """Update an exercise"""
        await ExerciseService.get_exercise_by_id(exercise_id, user_id)
        
        update_data["updated_at"] = datetime.now()
        
        result = await db.get_collection("exercises").update_one(
            {"_id": ObjectId(exercise_id), "user_id": user_id},
            {"$set": update_data}
        )
        
        if result.modified_count == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No changes made"
            )
        
        return {"message": "Exercise updated successfully"}
    
    @staticmethod
    async def delete_exercise(exercise_id: str, user_id: str):
        """Delete an exercise"""
        await ExerciseService.get_exercise_by_id(exercise_id, user_id)
        
        result = await db.get_collection("exercises").delete_one({
            "_id": ObjectId(exercise_id),
            "user_id": user_id
        })
        
        if result.deleted_count == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Exercise not found"
            )
        
        # Also delete related progress entries
        await db.get_collection("progress").delete_many({"exercise_id": exercise_id})
        
        return {"message": "Exercise deleted successfully"}