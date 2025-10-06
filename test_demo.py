#!/usr/bin/env python3
"""
Test script for the FastAPI AuthKit Demo

This script demonstrates the complete authentication workflow:
1. Login with username/password to get JWT token
2. Use token to access protected routes
3. Show error handling for invalid credentials/tokens
"""

import requests
import json
from typing import Optional

# Server configuration
BASE_URL = "http://127.0.0.1:8003"

def test_public_endpoint():
    """Test public endpoint (no auth required)"""
    print("🌐 Testing public endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/")
        response.raise_for_status()
        print("✅ Public endpoint accessible")
        print(f"📄 Response: {json.dumps(response.json(), indent=2)}")
        return True
    except requests.RequestException as e:
        print(f"❌ Public endpoint failed: {e}")
        return False

def login_user(username: str, password: str) -> Optional[str]:
    """Login and return access token"""
    print(f"🔐 Logging in user: {username}")
    try:
        response = requests.post(
            f"{BASE_URL}/auth/token",
            data={"username": username, "password": password}
        )
        response.raise_for_status()
        token_data = response.json()
        print("✅ Login successful!")
        print(f"🎫 Token type: {token_data['token_type']}")
        print(f"⏰ Expires in: {token_data['expires_in']} seconds")
        return token_data["access_token"]
    except requests.RequestException as e:
        print(f"❌ Login failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
            try:
                error_detail = e.response.json()
                print(f"📄 Error details: {error_detail}")
            except:
                print(f"📄 Response text: {e.response.text}")
        return None

def test_protected_endpoint(token: str):
    """Test protected endpoint with valid token"""
    print("🛡️ Testing protected endpoint with valid token...")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/protected", headers=headers)
        response.raise_for_status()
        print("✅ Protected endpoint accessible with valid token")
        print(f"📄 Response: {json.dumps(response.json(), indent=2)}")
        return True
    except requests.RequestException as e:
        print(f"❌ Protected endpoint failed: {e}")
        return False

def test_user_me_endpoint(token: str):
    """Test user/me endpoint"""
    print("👤 Testing user info endpoint...")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{BASE_URL}/user/me", headers=headers)
        response.raise_for_status()
        print("✅ User info retrieved successfully")
        print(f"📄 User data: {json.dumps(response.json(), indent=2)}")
        return True
    except requests.RequestException as e:
        print(f"❌ User info failed: {e}")
        return False

def test_invalid_token():
    """Test protected endpoint with invalid token"""
    print("❌ Testing protected endpoint with invalid token...")
    try:
        headers = {"Authorization": "Bearer invalid-token-12345"}
        response = requests.get(f"{BASE_URL}/protected", headers=headers)
        if response.status_code == 401:
            print("✅ Invalid token correctly rejected (401 Unauthorized)")
            return True
        else:
            print(f"❌ Unexpected response: {response.status_code}")
            return False
    except requests.RequestException as e:
        print(f"❌ Request failed: {e}")
        return False

def test_no_token():
    """Test protected endpoint without token"""
    print("🚫 Testing protected endpoint without token...")
    try:
        response = requests.get(f"{BASE_URL}/protected")
        if response.status_code == 401:
            print("✅ Missing token correctly rejected (401 Unauthorized)")
            return True
        else:
            print(f"❌ Unexpected response: {response.status_code}")
            return False
    except requests.RequestException as e:
        print(f"❌ Request failed: {e}")
        return False

def test_invalid_credentials():
    """Test login with invalid credentials"""
    print("🔒 Testing login with invalid credentials...")
    token = login_user("alice", "wrong-password")
    if token is None:
        print("✅ Invalid credentials correctly rejected")
        return True
    else:
        print("❌ Invalid credentials unexpectedly accepted")
        return False

def main():
    """Run all tests"""
    print("🚀 FastAPI AuthKit Demo Test Suite")
    print("=" * 50)
    
    # Test server availability
    if not test_public_endpoint():
        print("❌ Server not available. Make sure to start: uvicorn standalone_demo:app --host 127.0.0.1 --port 8001")
        return
    
    print("\n" + "=" * 50)
    
    # Test authentication flow
    print("🔐 Testing Authentication Flow")
    print("-" * 30)
    
    # Login with valid credentials
    token = login_user("alice", "secret")
    if not token:
        print("❌ Cannot proceed without valid token")
        return
    
    # Test protected endpoints with valid token
    print("\n" + "-" * 30)
    test_protected_endpoint(token)
    print()
    test_user_me_endpoint(token)
    
    # Test error cases
    print("\n" + "=" * 50)
    print("🛡️ Testing Security & Error Handling")
    print("-" * 30)
    
    test_no_token()
    print()
    test_invalid_token()
    print()
    test_invalid_credentials()
    
    print("\n" + "=" * 50)
    print("✨ Test suite completed!")
    print("📚 API Documentation: http://127.0.0.1:8001/docs")
    print("🌐 Try the interactive docs to test authentication manually")

if __name__ == "__main__":
    main()