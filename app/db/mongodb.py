from motor.motor_asyncio import AsyncIOMotorClient
from typing import Optional
from app.core.config import settings

class MongoDB:
    client: Optional[AsyncIOMotorClient] = None
    database = None
    
    @classmethod
    async def connect(cls):
        """Connect to MongoDB"""
        try:
            cls.client = AsyncIOMotorClient(settings.mongodb_url)
            cls.database = cls.client[settings.database_name]
            print(f"✅ Connected to MongoDB: {settings.database_name}")
            
            # Create indexes
            await cls.create_indexes()
        except Exception as e:
            print(f"❌ MongoDB connection error: {e}")
            raise
    
    @classmethod
    async def close(cls):
        """Close MongoDB connection"""
        if cls.client:
            cls.client.close()
            print("✅ MongoDB connection closed")
    
    @classmethod
    async def create_indexes(cls):
        """Create database indexes for performance"""
        try:
            # Users collection - unique email
            await cls.database.users.create_index("email", unique=True)
            print("  📇 Index 'email' created on 'users'")
            
            # Exercises collection - user_id + name (compound index)
            await cls.database.exercises.create_index([("user_id", 1), ("name", 1)])
            print("  📇 Compound index 'user_id+name' created on 'exercises'")
            
            # Progress collection - user_id + date (for fast queries)
            await cls.database.progress.create_index([("user_id", 1), ("date", -1)])
            print("  📇 Compound index 'user_id+date' created on 'progress'")
            
            # Blacklisted tokens - automatic expiry (TTL index)
            # MongoDB will automatically delete expired documents
            await cls.database.blacklisted_tokens.create_index(
                "expires_at", 
                expireAfterSeconds=0  # MongoDB会自动删除过期的文档
            )
            print("  📇 TTL index 'expires_at' created on 'blacklisted_tokens'")
            
            # Blacklisted tokens - unique JTI for fast lookup
            await cls.database.blacklisted_tokens.create_index("jti", unique=True)
            print("  📇 Unique index 'jti' created on 'blacklisted_tokens'")
            
            # User tokens - for tracking user sessions (optional)
            await cls.database.user_tokens.create_index([("user_id", 1), ("created_at", -1)])
            print("  📇 Index 'user_id+created_at' created on 'user_tokens'")
            
            # User tokens - TTL for automatic cleanup
            await cls.database.user_tokens.create_index(
                "expires_at",
                expireAfterSeconds=0
            )
            print("  📇 TTL index 'expires_at' created on 'user_tokens'")
            
            print("✅ All indexes created successfully")
        except Exception as e:
            print(f"⚠️ Index creation warning: {e}")
    
    @classmethod
    def get_collection(cls, name: str):
        """Get a collection by name"""
        if cls.database is None:
            raise Exception("Database not connected. Call connect() first.")
        return cls.database[name]

# Singleton instance
db = MongoDB()