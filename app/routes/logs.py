# app/routes/logs.py
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from datetime import datetime, timedelta
from app.auth.deps import get_current_admin
from app.core.logging import DatabaseLogHandler
from app.db.mongodb import db

router = APIRouter(prefix="/logs", tags=["Logs"])

@router.get("/system")
async def get_system_logs(
    level: Optional[str] = Query(None, description="Log level (INFO, ERROR, WARNING)"),
    user_id: Optional[str] = Query(None, description="Filter by user ID"),
    action: Optional[str] = Query(None, description="Filter by action"),
    days: int = Query(7, ge=1, le=30, description="Number of days to look back"),
    limit: int = Query(100, ge=1, le=1000),
    skip: int = Query(0, ge=0),
    current_user: dict = Depends(get_current_admin)
):
    """Get system logs (Admin only)"""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    logs = await DatabaseLogHandler.get_logs(
        level=level,
        user_id=user_id,
        action=action,
        start_date=start_date,
        limit=limit,
        skip=skip
    )
    
    return {
        "logs": logs,
        "total": len(logs),
        "skip": skip,
        "limit": limit,
        "days": days
    }

@router.get("/access")
async def get_access_logs(
    days: int = Query(7, ge=1, le=30),
    path: Optional[str] = None,
    method: Optional[str] = None,
    limit: int = Query(100, ge=1, le=1000),
    skip: int = Query(0, ge=0),
    current_user: dict = Depends(get_current_admin)
):
    """Get access logs (Admin only)"""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    query = {"timestamp": {"$gte": start_date}}
    
    if path:
        query["path"] = {"$regex": path, "$options": "i"}
    if method:
        query["method"] = method
    
    cursor = db.get_collection("access_logs").find(query).sort("timestamp", -1).skip(skip).limit(limit)
    logs = await cursor.to_list(length=limit)
    
    for log in logs:
        log["_id"] = str(log["_id"])
    
    return {
        "logs": logs,
        "total": len(logs),
        "skip": skip,
        "limit": limit,
        "days": days
    }

@router.get("/user/{user_id}")
async def get_user_logs(
    user_id: str,
    days: int = Query(30, ge=1, le=90),
    limit: int = Query(100, ge=1, le=1000),
    current_user: dict = Depends(get_current_admin)
):
    """Get logs for specific user (Admin only)"""
    start_date = datetime.utcnow() - timedelta(days=days)
    
    logs = await DatabaseLogHandler.get_logs(
        user_id=user_id,
        start_date=start_date,
        limit=limit
    )
    
    return {
        "user_id": user_id,
        "logs": logs,
        "total": len(logs)
    }

@router.delete("/cleanup")
async def cleanup_logs(
    days: int = Query(30, ge=7, le=90, description="Keep logs from last N days"),
    current_user: dict = Depends(get_current_admin)
):
    """Delete old logs (Admin only)"""
    cutoff_date = datetime.utcnow() - timedelta(days=days)
    
    # Delete old system logs
    system_result = await db.get_collection("system_logs").delete_many(
        {"timestamp": {"$lt": cutoff_date}}
    )
    
    # Delete old access logs
    access_result = await db.get_collection("access_logs").delete_many(
        {"timestamp": {"$lt": cutoff_date}}
    )
    
    return {
        "message": f"Logs older than {days} days deleted",
        "system_logs_deleted": system_result.deleted_count,
        "access_logs_deleted": access_result.deleted_count
    }

@router.get("/stats")
async def get_logs_stats(
    current_user: dict = Depends(get_current_admin)
):
    """Get logs statistics (Admin only)"""
    # Count by level
    pipeline = [
        {"$group": {"_id": "$level", "count": {"$sum": 1}}}
    ]
    
    level_stats = []
    async for doc in db.get_collection("system_logs").aggregate(pipeline):
        level_stats.append({"level": doc["_id"], "count": doc["count"]})
    
    # Count by action
    action_pipeline = [
        {"$match": {"action": {"$ne": None}}},
        {"$group": {"_id": "$action", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 10}
    ]
    
    action_stats = []
    async for doc in db.get_collection("system_logs").aggregate(action_pipeline):
        action_stats.append({"action": doc["_id"], "count": doc["count"]})
    
    # Total counts
    total_system_logs = await db.get_collection("system_logs").count_documents({})
    total_access_logs = await db.get_collection("access_logs").count_documents({})
    
    return {
        "total_system_logs": total_system_logs,
        "total_access_logs": total_access_logs,
        "by_level": level_stats,
        "top_actions": action_stats
    }