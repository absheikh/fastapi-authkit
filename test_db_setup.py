#!/usr/bin/env python3
"""
Simple test to verify database functionality.

Tests basic database operations without requiring the full FastAPI app.
"""

import sys
import tempfile
from pathlib import Path

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

def test_database_basic():
    """Test basic database functionality"""
    try:
        print("🔍 Testing database imports...")
        
        # Test imports
        from sqlmodel import SQLModel, create_engine, Session
        from app.models.user import User, UserCreate, UserRole
        from app.auth.manager import DatabaseAuthManager, AuthConfig
        
        print("✅ Imports successful")
        
        # Test database creation
        print("🗄️ Creating in-memory database...")
        engine = create_engine("sqlite://", echo=False)
        SQLModel.metadata.create_all(engine)
        print("✅ Database created")
        
        # Test AuthManager
        print("🔐 Testing AuthManager...")
        config = AuthConfig(secret_key="test-key-123")
        auth_manager = DatabaseAuthManager(config)
        print("✅ AuthManager created")
        
        # Test user creation
        print("👤 Testing user creation...")
        with Session(engine) as session:
            user_data = UserCreate(
                email="test@example.com",
                username="testuser",
                password="testpass123"
            )
            
            user = auth_manager.create_user(session, user_data)
            print(f"✅ User created: {user.username} ({user.email})")
            
            # Test authentication
            auth_user = auth_manager.authenticate_user(
                session, 
                "testuser", 
                "testpass123"
            )
            
            if auth_user:
                print(f"✅ Authentication successful: {auth_user.username}")
            else:
                print("❌ Authentication failed")
                return False
                
            # Test token creation
            token = auth_manager.create_access_token(
                {"sub": str(auth_user.id), "username": auth_user.username}
            )
            print(f"✅ JWT token created: {token[:50]}...")
            
            # Test token verification
            payload = auth_manager.verify_access_token(token)
            if payload and payload.get("username") == "testuser":
                print("✅ Token verification successful")
            else:
                print("❌ Token verification failed")
                return False
                
            # Test refresh token
            refresh_token = auth_manager.create_refresh_token(session, auth_user.id)
            print(f"✅ Refresh token created: {refresh_token.token}")
        
        print("\n🎉 All database tests passed!")
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("Make sure to install dependencies: pip install sqlmodel fastapi python-jose pydantic-settings")
        return False
    except Exception as e:
        print(f"❌ Test error: {e}")
        return False

def main():
    """Main test function"""
    print("🧪 FastAPI AuthKit Database Functionality Test")
    print("=" * 50)
    
    if test_database_basic():
        print("\n✅ Database setup is working correctly!")
        print("You can now run:")
        print("  - python run_db_server.py  (start the server)")
        print("  - python run_db_tests.py   (run full test suite)")
        return 0
    else:
        print("\n❌ Database setup has issues!")
        return 1

if __name__ == "__main__":
    sys.exit(main())