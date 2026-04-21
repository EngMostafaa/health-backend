from fastapi import APIRouter, Depends, HTTPException, status
from app.schemas.user import UserUpdate, UserResponse
from app.auth.deps import get_current_user
from app.db.mongodb import db
from bson import ObjectId
from datetime import datetime

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/profile", response_model=UserResponse)
async def get_profile(current_user: dict = Depends(get_current_user)):
    """Get current user profile"""
    return UserResponse(
        id=str(current_user["_id"]),
        email=current_user["email"],
        role=current_user.get("role", "user"),
        full_name=current_user.get("full_name"),
        age=current_user.get("age"),
        weight=current_user.get("weight"),
        height=current_user.get("height"),
        created_at=current_user["created_at"]
    )

@router.put("/profile", response_model=UserResponse)
async def update_profile(
    update_data: UserUpdate,
    current_user: dict = Depends(get_current_user)
):
    """Update current user profile"""
    update_dict = {k: v for k, v in update_data.dict().items() if v is not None}
    update_dict["updated_at"] = datetime.now()
    
    result = await db.get_collection("users").update_one(
        {"_id": current_user["_id"]},
        {"$set": update_dict}
    )
    
    if result.modified_count == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No changes made"
        )
    
    # Get updated user
    updated_user = await db.get_collection("users").find_one({"_id": current_user["_id"]})
    
    return UserResponse(
        id=str(updated_user["_id"]),
        email=updated_user["email"],
        role=updated_user.get("role", "user"),
        full_name=updated_user.get("full_name"),
        age=updated_user.get("age"),
        weight=updated_user.get("weight"),
        height=updated_user.get("height"),
        created_at=updated_user["created_at"]
    )