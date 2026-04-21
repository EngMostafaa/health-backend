# scripts/create_admin.py
import asyncio
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.db.mongodb import db
from app.core.security import hash_password
from datetime import datetime, timezone

async def create_admin():
    """Create initial admin user"""
    print("🔧 Connecting to MongoDB...")
    await db.connect()
    
    admin_email = "admin@healthapp.com"
    admin_password = "Admin123456!"
    
    # Check if admin exists
    print(f"📧 Checking if admin exists: {admin_email}")
    existing = await db.get_collection("users").find_one({"email": admin_email})
    
    if existing:
        print(f"⚠️ Admin user already exists: {admin_email}")
        print(f"   Role: {existing.get('role')}")
        print(f"   Status: {existing.get('status')}")
        await db.close()
        return
    
    # Create admin
    print("👤 Creating admin user...")
    admin_user = {
        "email": admin_email,
        "password": hash_password(admin_password),
        "role": "admin",
        "status": "active",
        "is_verified": True,
        "full_name": "System Administrator",
        "created_at": datetime.now(timezone.utc),
        "updated_at": datetime.now(timezone.utc)
    }
    
    result = await db.get_collection("users").insert_one(admin_user)
    
    print("\n" + "="*50)
    print("✅ ADMIN USER CREATED SUCCESSFULLY!")
    print("="*50)
    print(f"   📧 Email: {admin_email}")
    print(f"   🔑 Password: {admin_password}")
    print(f"   🆔 User ID: {result.inserted_id}")
    print(f"   👔 Role: admin")
    print("="*50)
    print("\n⚠️  IMPORTANT: Save these credentials and delete this script in production!")
    
    await db.close()

if __name__ == "__main__":
    asyncio.run(create_admin())