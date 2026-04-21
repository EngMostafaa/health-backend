# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.rate_limiter import init_rate_limiter
from app.db.mongodb import db
from app.auth.routes import router as auth_router
from app.routes import exercises, users, admin

# Create FastAPI app FIRST
app = FastAPI(
    title=settings.app_name,
    description="Health & Fitness Backend API",
    version="1.0.0",
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None
)

# Initialize rate limiter
init_rate_limiter(app)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers AFTER app is created
app.include_router(auth_router)
app.include_router(exercises.router)
app.include_router(users.router)
app.include_router(admin.router)

@app.on_event("startup")
async def startup_event():
    """Connect to database on startup"""
    await db.connect()
    print("🚀 Server started successfully!")

@app.on_event("shutdown")
async def shutdown_event():
    """Disconnect from database on shutdown"""
    await db.close()
    print("👋 Server shutting down...")

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": f"Welcome to {settings.app_name}",
        "status": "running",
        "docs": "/docs" if settings.debug else "disabled"
    }

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "database": "connected"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )