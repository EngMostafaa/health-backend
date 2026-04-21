# app/core/logging.py
import logging
import sys
import json
from datetime import datetime
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Any, Dict
from fastapi import Request, Response
import time
from bson import ObjectId

# Create logs directory
log_dir = Path("logs")
log_dir.mkdir(exist_ok=True)

# Custom JSON formatter
class JSONFormatter(logging.Formatter):
    def format(self, record):
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # Add exception info if present
        if record.exc_info:
            log_entry["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields if present
        if hasattr(record, 'user_id'):
            log_entry["user_id"] = record.user_id
        if hasattr(record, 'ip_address'):
            log_entry["ip_address"] = record.ip_address
        if hasattr(record, 'user_agent'):
            log_entry["user_agent"] = record.user_agent
        
        return json.dumps(log_entry)

# Setup logging configuration
def setup_logging(log_level: str = "INFO", json_format: bool = True):
    """Setup application logging"""
    
    # Root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level.upper()))
    
    # Clear existing handlers
    root_logger.handlers.clear()
    
    # Console handler (for development)
    console_handler = logging.StreamHandler(sys.stdout)
    if json_format:
        console_handler.setFormatter(JSONFormatter())
    else:
        console_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
    root_logger.addHandler(console_handler)
    
    # File handler - all logs
    file_handler = RotatingFileHandler(
        log_dir / "app.log",
        maxBytes=10_485_760,  # 10MB
        backupCount=10
    )
    if json_format:
        file_handler.setFormatter(JSONFormatter())
    else:
        file_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
    root_logger.addHandler(file_handler)
    
    # Error file handler
    error_handler = RotatingFileHandler(
        log_dir / "error.log",
        maxBytes=10_485_760,
        backupCount=10
    )
    error_handler.setLevel(logging.ERROR)
    if json_format:
        error_handler.setFormatter(JSONFormatter())
    else:
        error_handler.setFormatter(logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        ))
    root_logger.addHandler(error_handler)
    
    print(f"✅ Logging initialized (level: {log_level}, json: {json_format})")
    return root_logger

def get_logger(name: str) -> logging.Logger:
    """Get a logger instance"""
    return logging.getLogger(name)

# Database logging (store logs in MongoDB for persistence)
class DatabaseLogHandler:
    """Handler to store logs in MongoDB"""
    
    @staticmethod
    async def log_to_db(
        level: str,
        message: str,
        user_id: str = None,
        action: str = None,
        ip_address: str = None,
        user_agent: str = None,
        details: Dict = None
    ):
        """Store log entry in MongoDB"""
        from app.db.mongodb import db
        
        log_entry = {
            "timestamp": datetime.utcnow(),
            "level": level,
            "message": message,
            "user_id": user_id,
            "action": action,
            "ip_address": ip_address,
            "user_agent": user_agent,
            "details": details or {}
        }
        
        try:
            await db.get_collection("system_logs").insert_one(log_entry)
        except Exception as e:
            print(f"Failed to write log to database: {e}")
    
    @staticmethod
    async def get_logs(
        level: str = None,
        user_id: str = None,
        action: str = None,
        start_date: datetime = None,
        end_date: datetime = None,
        limit: int = 100,
        skip: int = 0
    ):
        """Retrieve logs from MongoDB"""
        from app.db.mongodb import db
        
        query = {}
        
        if level:
            query["level"] = level
        if user_id:
            query["user_id"] = user_id
        if action:
            query["action"] = action
        if start_date or end_date:
            query["timestamp"] = {}
            if start_date:
                query["timestamp"]["$gte"] = start_date
            if end_date:
                query["timestamp"]["$lte"] = end_date
        
        cursor = db.get_collection("system_logs").find(query).sort("timestamp", -1).skip(skip).limit(limit)
        logs = await cursor.to_list(length=limit)
        
        # Convert ObjectId to string
        for log in logs:
            log["_id"] = str(log["_id"])
        
        return logs

# Middleware for logging all requests
async def logging_middleware(request: Request, call_next):
    """Log all HTTP requests and responses"""
    logger = get_logger("access")
    start_time = time.time()
    
    # Get client info
    client_ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")
    
    # Log request
    logger.info(
        f"Request: {request.method} {request.url.path} - "
        f"IP: {client_ip} - "
        f"UA: {user_agent[:50]}"
    )
    
    # Add to database (async, don't wait)
    from app.db.mongodb import db
    try:
        await db.get_collection("access_logs").insert_one({
            "timestamp": datetime.utcnow(),
            "method": request.method,
            "path": request.url.path,
            "ip_address": client_ip,
            "user_agent": user_agent,
            "query_params": dict(request.query_params),
            "headers": dict(request.headers)
        })
    except:
        pass
    
    try:
        response = await call_next(request)
        
        # Log response
        process_time = time.time() - start_time
        logger.info(
            f"Response: {request.method} {request.url.path} - "
            f"Status: {response.status_code} - "
            f"Time: {process_time:.3f}s"
        )
        
        return response
        
    except Exception as e:
        process_time = time.time() - start_time
        logger.error(
            f"Exception: {request.method} {request.url.path} - "
            f"Error: {str(e)} - "
            f"Time: {process_time:.3f}s",
            exc_info=True
        )
        raise