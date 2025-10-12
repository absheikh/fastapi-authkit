"""
Demonstration script for role-based access control.

This script demonstrates:
1. User roles: USER, ADMIN, MODERATOR
2. Role-specific endpoints and access patterns
3. Multi-role endpoints
4. Access denied scenarios (403 errors)
"""

import requests
import json

BASE_URL = "http://127.0.0.1:8004"

def test_role_based_access():
    print("🧪 Testing Role-Based Access Control...")
    print("=" * 80)
    
    # Test data for different user roles
    users = {
        "user": {
            "email": "user@example.com",
            "username": "regularuser",
            "password": "userpass123",
            "role": "user"
        },
        "admin": {
            "email": "admin@example.com", 
            "username": "adminuser",
            "password": "adminpass123",
            "role": "admin"
        },
        "moderator": {
            "email": "mod@example.com",
            "username": "moduser", 
            "password": "modpass123",
            "role": "moderator"
        }
    }
    
    tokens = {}
    
    # Register all users and get tokens
    print("📝 Registering users and obtaining tokens...")
    for role, user_data in users.items():
        print(f"  - Registering {role} user: {user_data['username']}")
        
        # Register user
        register_response = requests.post(f"{BASE_URL}/auth/register", json=user_data)
        if register_response.status_code == 200:
            print(f"    ✅ Registration successful")
        else:
            print(f"    ⚠️  Registration: {register_response.json()}")
        
        # Login to get token
        login_response = requests.post(f"{BASE_URL}/auth/token", data={
            "username": user_data["username"],
            "password": user_data["password"]
        })
        
        if login_response.status_code == 200:
            tokens[role] = login_response.json()["access_token"]
            print(f"    🔑 Login successful, token obtained")
        else:
            print(f"    ❌ Login failed: {login_response.json()}")
            return
    
    print("\n" + "=" * 80)
    
    # Test role-specific endpoints
    endpoints_tests = [
        {
            "endpoint": "/admin",
            "description": "Admin-only endpoint",
            "allowed_roles": ["admin"],
            "forbidden_roles": ["user", "moderator"]
        },
        {
            "endpoint": "/moderator", 
            "description": "Moderator-only endpoint",
            "allowed_roles": ["moderator"],
            "forbidden_roles": ["user", "admin"]
        },
        {
            "endpoint": "/admin-or-moderator",
            "description": "Admin or Moderator endpoint",
            "allowed_roles": ["admin", "moderator"],
            "forbidden_roles": ["user"]
        },
        {
            "endpoint": "/user-only",
            "description": "Regular user-only endpoint", 
            "allowed_roles": ["user"],
            "forbidden_roles": ["admin", "moderator"]
        },
        {
            "endpoint": "/protected",
            "description": "General protected endpoint (all authenticated users)",
            "allowed_roles": ["user", "admin", "moderator"],
            "forbidden_roles": []
        }
    ]
    
    for test in endpoints_tests:
        print(f"🔐 Testing {test['description']}: {test['endpoint']}")
        
        # Test allowed roles
        for role in test['allowed_roles']:
            if role in tokens:
                response = requests.get(f"{BASE_URL}{test['endpoint']}", headers={
                    "Authorization": f"Bearer {tokens[role]}"
                })
                
                if response.status_code == 200:
                    print(f"  ✅ {role.upper()} user: Access granted (200)")
                    data = response.json()
                    if 'message' in data:
                        print(f"     Message: {data['message']}")
                else:
                    print(f"  ❌ {role.upper()} user: Access denied ({response.status_code})")
                    print(f"     Error: {response.json().get('detail', 'Unknown error')}")
        
        # Test forbidden roles
        for role in test['forbidden_roles']:
            if role in tokens:
                response = requests.get(f"{BASE_URL}{test['endpoint']}", headers={
                    "Authorization": f"Bearer {tokens[role]}"
                })
                
                if response.status_code == 403:
                    print(f"  ✅ {role.upper()} user: Correctly denied (403)")
                    error_detail = response.json().get('detail', '')
                    print(f"     Reason: {error_detail}")
                elif response.status_code == 200:
                    print(f"  ❌ {role.upper()} user: Should have been denied but got access!")
                else:
                    print(f"  ⚠️  {role.upper()} user: Unexpected status ({response.status_code})")
        
        print()
    
    # Test unauthorized access (no token)
    print("🔒 Testing unauthorized access (no token):")
    test_endpoints = ["/admin", "/moderator", "/admin-or-moderator", "/user-only", "/protected"]
    
    for endpoint in test_endpoints:
        response = requests.get(f"{BASE_URL}{endpoint}")
        if response.status_code == 401:
            print(f"  ✅ {endpoint}: Correctly requires authentication (401)")
        else:
            print(f"  ❌ {endpoint}: Should require authentication but got {response.status_code}")
    
    print("\n" + "=" * 80)
    print("🎯 Role-Based Access Control Summary:")
    print("  - USER role: Can access /user-only and /protected")
    print("  - ADMIN role: Can access /admin, /admin-or-moderator, and /protected")
    print("  - MODERATOR role: Can access /moderator, /admin-or-moderator, and /protected")
    print("  - All role-specific endpoints correctly deny access to unauthorized roles")
    print("  - All endpoints require authentication (return 401 without token)")
    
    # Test admin functionality
    print("\n🔧 Testing admin-specific functionality:")
    if "admin" in tokens:
        response = requests.get(f"{BASE_URL}/users", headers={
            "Authorization": f"Bearer {tokens['admin']}"
        })
        
        if response.status_code == 200:
            users_list = response.json()
            print(f"  ✅ Admin can list users: {len(users_list)} users found")
            for user in users_list:
                print(f"     - {user['username']} ({user['role']}) - Active: {user['is_active']}")
        else:
            print(f"  ❌ Admin user list failed: {response.json()}")
    
    # Test regular user trying to access admin functionality
    if "user" in tokens:
        response = requests.get(f"{BASE_URL}/users", headers={
            "Authorization": f"Bearer {tokens['user']}"
        })
        
        if response.status_code == 403:
            print(f"  ✅ Regular user correctly denied admin functionality (403)")
        else:
            print(f"  ❌ Regular user should be denied admin access")
    
    print("\n🏁 Role-based access control demonstration completed!")
    print("=" * 80)


def demonstrate_role_enum():
    """Demonstrate the role enumeration values"""
    print("\n📋 Available User Roles:")
    print("  - USER: Regular application users")
    print("  - ADMIN: Full administrative access")
    print("  - MODERATOR: Content moderation and limited admin functions")
    print("\n🔧 Role-Based Endpoints:")
    print("  GET /admin           - Admin only")
    print("  GET /moderator       - Moderator only") 
    print("  GET /admin-or-moderator - Admin OR Moderator")
    print("  GET /user-only       - Regular users only")
    print("  GET /protected       - Any authenticated user")
    print("  GET /users           - Admin only (user management)")


if __name__ == "__main__":
    demonstrate_role_enum()
    try:
        test_role_based_access()
    except requests.exceptions.ConnectionError:
        print("❌ Error: Cannot connect to server at http://127.0.0.1:8004")
        print("Please start the server first with: python run_db_server.py")
    except Exception as e:
        print(f"❌ Error occurred: {e}")