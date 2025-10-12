"""
Demonstration script for the /me endpoint functionality.

This script demonstrates:
1. GET /me without token -> 401 Unauthorized  
2. Register user -> Login -> GET /me with token -> Returns user data
"""

import requests
import json

BASE_URL = "http://127.0.0.1:8004"

def test_me_endpoint():
    print("🧪 Testing /me endpoint functionality...")
    print("=" * 60)
    
    # Test 1: /me without token should return 401
    print("🔒 Test 1: GET /me without token (should return 401)")
    response = requests.get(f"{BASE_URL}/me")
    print(f"Status Code: {response.status_code}")
    print(f"Response: {response.json()}")
    assert response.status_code == 401, "Expected 401 Unauthorized"
    print("✅ Test 1 passed: Correctly returned 401\n")
    
    # Test 2: Register user, login, then test /me with valid token
    print("👤 Test 2: Register user -> Login -> GET /me with token")
    
    # Step 2a: Register user
    user_data = {
        "email": "demo@example.com",
        "username": "demouser",
        "password": "demopass123",
        "role": "user"
    }
    
    print("📝 Registering user...")
    register_response = requests.post(f"{BASE_URL}/auth/register", json=user_data)
    print(f"Registration Status: {register_response.status_code}")
    
    if register_response.status_code == 200:
        print("✅ User registered successfully")
    else:
        print(f"📋 Registration response: {register_response.json()}")
    
    # Step 2b: Login to get token
    print("🔑 Logging in to get access token...")
    login_data = {
        "username": user_data["username"],
        "password": user_data["password"]
    }
    
    login_response = requests.post(f"{BASE_URL}/auth/token", data=login_data)
    print(f"Login Status: {login_response.status_code}")
    
    if login_response.status_code != 200:
        print(f"❌ Login failed: {login_response.json()}")
        return
    
    token_data = login_response.json()
    access_token = token_data["access_token"]
    print("✅ Login successful, got access token")
    
    # Step 2c: Test /me with valid token
    print("🔍 Testing GET /me with valid token...")
    headers = {"Authorization": f"Bearer {access_token}"}
    
    me_response = requests.get(f"{BASE_URL}/me", headers=headers)
    print(f"Status Code: {me_response.status_code}")
    
    if me_response.status_code == 200:
        user_info = me_response.json()
        print("✅ /me endpoint returned user data:")
        print(json.dumps(user_info, indent=2))
        
        # Verify the data
        assert user_info["email"] == user_data["email"]
        assert user_info["username"] == user_data["username"] 
        assert user_info["role"] == user_data["role"]
        assert user_info["is_active"] is True
        assert "id" in user_info
        assert "created_at" in user_info
        assert "password" not in user_info  # Ensure password not returned
        
        print("✅ All user data verified correctly")
    else:
        print(f"❌ /me failed: {me_response.json()}")
        return
    
    print("\n🎉 All tests passed! /me endpoint working correctly.")
    print("=" * 60)
    
    # Test 3: Test /me vs /user/me consistency 
    print("🔄 Test 3: Verify /me and /user/me return same data")
    user_me_response = requests.get(f"{BASE_URL}/user/me", headers=headers)
    
    if user_me_response.status_code == 200:
        user_me_data = user_me_response.json()
        me_data = me_response.json()
        
        if user_me_data == me_data:
            print("✅ /me and /user/me return identical data")
        else:
            print("⚠️  /me and /user/me return different data")
            print(f"/me: {me_data}")
            print(f"/user/me: {user_me_data}")
    
    print("🏁 Demo completed successfully!")

if __name__ == "__main__":
    try:
        test_me_endpoint()
    except requests.exceptions.ConnectionError:
        print("❌ Error: Cannot connect to server at http://127.0.0.1:8004")
        print("Please start the server first with: python run_db_server.py")
    except Exception as e:
        print(f"❌ Error occurred: {e}")