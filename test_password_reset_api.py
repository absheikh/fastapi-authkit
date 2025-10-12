"""
Test script for password reset functionality.

This script demonstrates the complete password reset workflow:
1. Register a user
2. Request password reset
3. Reset password with token
4. Login with new password
"""

import requests
import json
import sys


def test_password_reset_flow():
    """Test the complete password reset workflow."""
    base_url = "http://localhost:8000"
    
    print("🧪 Testing Password Reset Flow")
    print("=" * 50)
    
    # Step 1: Register a test user
    print("\n1️⃣ Registering test user...")
    register_data = {
        "username": "passwordtest",
        "email": "passwordtest@example.com", 
        "password": "originalpass123"
    }
    
    try:
        response = requests.post(f"{base_url}/auth/register", json=register_data)
        if response.status_code == 200:
            print("✅ User registered successfully")
        else:
            print(f"❌ Registration failed: {response.text}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Server not running. Please start the FastAPI server first:")
        print("   python -m uvicorn app_with_db:app --reload")
        return False
    
    # Step 2: Request password reset
    print("\n2️⃣ Requesting password reset...")
    forgot_data = {
        "email": "passwordtest@example.com"
    }
    
    response = requests.post(f"{base_url}/auth/forgot-password", json=forgot_data)
    if response.status_code == 200:
        data = response.json()
        print("✅ Password reset requested")
        print(f"📧 Message: {data['message']}")
        
        if "token" in data:
            reset_token = data["token"]
            print(f"🔑 Reset token (dev mode): {reset_token}")
        else:
            print("❌ No reset token returned")
            return False
    else:
        print(f"❌ Password reset request failed: {response.text}")
        return False
    
    # Step 3: Reset password
    print("\n3️⃣ Resetting password...")
    reset_data = {
        "token": reset_token,
        "new_password": "newpassword123"
    }
    
    response = requests.post(f"{base_url}/auth/reset-password", json=reset_data)
    if response.status_code == 200:
        data = response.json()
        print("✅ Password reset successful")
        print(f"📝 Message: {data['message']}")
    else:
        print(f"❌ Password reset failed: {response.text}")
        return False
    
    # Step 4: Login with new password
    print("\n4️⃣ Testing login with new password...")
    login_data = {
        "username": "passwordtest",
        "password": "newpassword123"
    }
    
    response = requests.post(f"{base_url}/auth/token", data=login_data)
    if response.status_code == 200:
        data = response.json()
        print("✅ Login successful with new password")
        print(f"🎫 Access token received: {data['access_token'][:50]}...")
    else:
        print(f"❌ Login failed: {response.text}")
        return False
    
    # Step 5: Verify old password doesn't work
    print("\n5️⃣ Verifying old password doesn't work...")
    old_login_data = {
        "username": "passwordtest",
        "password": "originalpass123"
    }
    
    response = requests.post(f"{base_url}/auth/token", data=old_login_data)
    if response.status_code == 401:
        print("✅ Old password correctly rejected")
    else:
        print(f"❌ Old password still works! Security issue: {response.text}")
        return False
    
    print("\n🎉 Password reset flow completed successfully!")
    return True


def test_security_scenarios():
    """Test security scenarios."""
    base_url = "http://localhost:8000"
    
    print("\n🔒 Testing Security Scenarios")
    print("=" * 50)
    
    # Test 1: Invalid token
    print("\n🧪 Test: Invalid reset token")
    reset_data = {
        "token": "invalid-token-12345",
        "new_password": "newpass123"
    }
    
    response = requests.post(f"{base_url}/auth/reset-password", json=reset_data)
    if response.status_code == 400:
        print("✅ Invalid token correctly rejected")
    else:
        print(f"❌ Invalid token accepted! Security issue: {response.text}")
        return False
    
    # Test 2: Non-existent email
    print("\n🧪 Test: Non-existent email")
    forgot_data = {
        "email": "nonexistent@example.com"
    }
    
    response = requests.post(f"{base_url}/auth/forgot-password", json=forgot_data)
    if response.status_code == 200:
        data = response.json()
        print("✅ Non-existent email handled securely")
        print(f"📝 Message: {data['message']}")
        # Should not have token for non-existent user
        if "token" not in data or data["token"] is None:
            print("✅ No token provided for non-existent user")
        else:
            print("❌ Token provided for non-existent user")
    else:
        print(f"❌ Unexpected response: {response.text}")
        return False
    
    # Test 3: Invalid email format
    print("\n🧪 Test: Invalid email format")
    forgot_data = {
        "email": "not-an-email"
    }
    
    response = requests.post(f"{base_url}/auth/forgot-password", json=forgot_data)
    if response.status_code == 422:
        print("✅ Invalid email format correctly rejected")
    else:
        print(f"❌ Invalid email format accepted: {response.text}")
        return False
    
    print("\n🔒 Security tests completed successfully!")
    return True


if __name__ == "__main__":
    print("📧 Password Reset API Tester")
    print("🚀 Make sure the FastAPI server is running on http://localhost:8000")
    print("   Command: python -m uvicorn app_with_db:app --reload")
    
    input("\n⏸️  Press Enter when the server is ready...")
    
    # Run tests
    workflow_success = test_password_reset_flow()
    security_success = test_security_scenarios()
    
    if workflow_success and security_success:
        print("\n🎊 All tests passed! Password reset functionality is working correctly.")
        sys.exit(0)
    else:
        print("\n❌ Some tests failed. Please check the implementation.")
        sys.exit(1)