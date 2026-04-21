# test_mongo.py
import asyncio
from motor.motor_asyncio import AsyncIOMotorClient

async def test_mongo():
    try:
        client = AsyncIOMotorClient("mongodb://localhost:27017")
        db = client.test_db
        
        # Test insert
        result = await db.test.insert_one({"name": "test"})
        print(f"✅ Insert successful: {result.inserted_id}")
        
        # Test find
        doc = await db.test.find_one({"name": "test"})
        print(f"✅ Find successful: {doc}")
        
        client.close()
        print("🎉 MongoDB is working perfectly!")
        return True
    except Exception as e:
        print(f"❌ MongoDB error: {e}")
        return False

if __name__ == "__main__":
    asyncio.run(test_mongo())