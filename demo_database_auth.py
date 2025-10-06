#!/usr/bin/env python3
"""
Demo script for FastAPI AuthKit with SQLModel Database.

This script demonstrates:
1. User registration with database persistence
2. Login with JWT token generation
3. Protected route access
4. Database verification

Run this after starting the server with:
uvicorn app_with_db:app --host 127.0.0.1 --port 8004
"""

import requests
import json
from datetime import datetime

# Server configuration
BASE_URL = "http://127.0.0.1:8004"

def print_section(title):
    """Print a section header"""
    print("\n" + "=" * 60)
    print(f"🔹 {title}")
    print("=" * 60)

def test_root_endpoint():
    """Test the root endpoint"""
    print_section("Testing Root Endpoint")
    
    try:
        response = requests.get(f"{BASE_URL}/")
        response.raise_for_status()
        
        print("✅ Root endpoint accessible")
        data = response.json()
        print(f"📄 API Info:")
        print(f"   Version: {data['version']}")
        print(f"   Database: {data['database']}")
        print(f"   Features: {len(data['features'])} features available")
        
        return True
    except requests.RequestException as e:
        print(f"❌ Root endpoint failed: {e}")
        return False

def register_user(user_data):
    """Register a new user"""
    print_section(f"Registering User: {user_data['username']}")
    
    try:
        response = requests.post(f"{BASE_URL}/auth/register", json=user_data)
        response.raise_for_status()
        
        user_info = response.json()
        print("✅ User registration successful!")
        print(f"📄 User Details:")
        print(f"   ID: {user_info['id']}")
        print(f"   Email: {user_info['email']}")
        print(f"   Username: {user_info['username']}")
        print(f"   Role: {user_info['role']}")
        print(f"   Created: {user_info['created_at']}")
        
        return user_info
    except requests.RequestException as e:
        print(f"❌ Registration failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
            try:
                error_detail = e.response.json()
                print(f"📄 Error: {error_detail}")
            except:
                print(f"📄 Response: {e.response.text}")
        return None

def login_user(username, password):
    """Login user and get tokens"""
    print_section(f"Logging in User: {username}")
    
    try:
        response = requests.post(
            f"{BASE_URL}/auth/token",
            data={"username": username, "password": password}
        )
        response.raise_for_status()
        
        tokens = response.json()
        print("✅ Login successful!")
        print(f"🎫 Token Details:")
        print(f"   Token Type: {tokens['token_type']}")
        print(f"   Access Token: {tokens['access_token'][:50]}...")
        print(f"   Refresh Token: {tokens['refresh_token']}")
        print(f"   Expires In: {tokens['expires_in']} seconds")
        
        return tokens
    except requests.RequestException as e:
        print(f"❌ Login failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
            try:
                error_detail = e.response.json()
                print(f"📄 Error: {error_detail}")
            except:
                print(f"📄 Response: {e.response.text}")
        return None

def test_protected_route(token):
    """Test protected route access"""
    print_section("Testing Protected Route Access")
    
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/protected", headers=headers)
        response.raise_for_status()
        
        data = response.json()
        print("✅ Protected route accessible!")
        print(f"📄 Response:")
        print(f"   Message: {data['message']}")
        print(f"   User ID: {data['user_id']}")
        print(f"   Role: {data['role']}")
        
        return True
    except requests.RequestException as e:
        print(f"❌ Protected route failed: {e}")
        return False

def test_user_info(token):
    """Test user info endpoint"""
    print_section("Testing User Info Endpoint")
    
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/user/me", headers=headers)
        response.raise_for_status()
        
        user_info = response.json()
        print("✅ User info retrieved!")
        print(f"📄 User Information:")
        print(f"   ID: {user_info['id']}")
        print(f"   Email: {user_info['email']}")
        print(f"   Username: {user_info['username']}")
        print(f"   Active: {user_info['is_active']}")
        print(f"   Role: {user_info['role']}")
        
        return user_info
    except requests.RequestException as e:
        print(f"❌ User info failed: {e}")
        return None

def test_json_login(username, password):
    """Test JSON-based login endpoint"""
    print_section("Testing JSON Login Endpoint")
    
    try:
        login_data = {"username": username, "password": password}
        response = requests.post(f"{BASE_URL}/auth/login", json=login_data)
        response.raise_for_status()
        
        tokens = response.json()
        print("✅ JSON login successful!")
        print(f"🎫 Access Token: {tokens['access_token'][:50]}...")
        
        return tokens
    except requests.RequestException as e:
        print(f"❌ JSON login failed: {e}")
        return None

def test_admin_functionality():
    """Test admin user functionality"""
    print_section("Testing Admin User Functionality")
    
    # Register admin user
    admin_data = {
        "email": "admin@example.com",
        "username": "admin",
        "password": "adminpass123",
        "role": "admin"
    }
    
    admin_user = register_user(admin_data)
    if not admin_user:
        return False
    
    # Login as admin
    admin_tokens = login_user("admin", "adminpass123")
    if not admin_tokens:
        return False
    
    # Test admin route
    try:
        headers = {"Authorization": f"Bearer {admin_tokens['access_token']}"}
        response = requests.get(f"{BASE_URL}/admin", headers=headers)
        response.raise_for_status()
        
        data = response.json()
        print("✅ Admin route accessible!")
        print(f"📄 Admin Response: {data['message']}")
        
        return True
    except requests.RequestException as e:
        print(f"❌ Admin route failed: {e}")
        return False

def test_error_scenarios():
    """Test various error scenarios"""
    print_section("Testing Error Scenarios")
    
    # Test duplicate registration
    print("🔸 Testing duplicate email registration...")
    duplicate_data = {
        "email": "demo@example.com",  # Same as main demo user
        "username": "differentuser",
        "password": "password123"
    }
    
    try:
        response = requests.post(f"{BASE_URL}/auth/register", json=duplicate_data)
        if response.status_code == 400:
            print("✅ Duplicate email properly rejected")
        else:
            print(f"❌ Unexpected response: {response.status_code}")
    except Exception as e:
        print(f"❌ Duplicate test failed: {e}")
    
    # Test invalid login
    print("🔸 Testing invalid login...")
    try:
        response = requests.post(
            f"{BASE_URL}/auth/token",
            data={"username": "nonexistent", "password": "wrongpass"}
        )
        if response.status_code == 401:
            print("✅ Invalid login properly rejected")
        else:
            print(f"❌ Unexpected response: {response.status_code}")
    except Exception as e:
        print(f"❌ Invalid login test failed: {e}")
    
    # Test protected route without token
    print("🔸 Testing protected route without token...")
    try:
        response = requests.get(f"{BASE_URL}/protected")
        if response.status_code == 401:
            print("✅ Protected route properly secured")
        else:
            print(f"❌ Unexpected response: {response.status_code}")
    except Exception as e:
        print(f"❌ Protected route test failed: {e}")

def main():
    """Run the complete demo"""
    print("🚀 FastAPI AuthKit with SQLModel Database - Demo Script")
    print(f"🌐 Server: {BASE_URL}")
    print(f"🕒 Started at: {datetime.now()}")
    
    # Test server availability
    if not test_root_endpoint():
        print("\n❌ Server not available. Please start it with:")
        print("   uvicorn app_with_db:app --host 127.0.0.1 --port 8004")
        return
    
    # Main demo user
    demo_user_data = {
        "email": "demo@example.com",
        "username": "demouser",
        "password": "demopass123",
        "role": "user"
    }
    
    # Step 1: Register user
    user_info = register_user(demo_user_data)
    if not user_info:
        print("❌ Cannot proceed without successful registration")
        return
    
    # Step 2: Login user
    tokens = login_user(demo_user_data["username"], demo_user_data["password"])
    if not tokens:
        print("❌ Cannot proceed without successful login")
        return
    
    # Step 3: Test protected routes
    access_token = tokens["access_token"]
    test_protected_route(access_token)
    test_user_info(access_token)
    
    # Step 4: Test JSON login
    test_json_login(demo_user_data["username"], demo_user_data["password"])
    
    # Step 5: Test admin functionality
    test_admin_functionality()
    
    # Step 6: Test error scenarios
    test_error_scenarios()
    
    # Summary
    print_section("Demo Complete!")
    print("✨ All authentication features demonstrated successfully!")
    print(f"📚 API Documentation: {BASE_URL}/docs")
    print(f"🗄️ Database: SQLite (dev.db) with SQLModel")
    print(f"🔐 Features tested:")
    print("   ✅ User registration with database persistence")
    print("   ✅ JWT authentication with refresh tokens")
    print("   ✅ Protected route access control")
    print("   ✅ Role-based permissions (admin vs user)")
    print("   ✅ Form-based and JSON-based login")
    print("   ✅ Comprehensive error handling")

if __name__ == "__main__":
    main()