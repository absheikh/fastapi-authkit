"""
Tests for AuthManager JWT functionality and /auth/token endpoint.
"""

import pytest
from fastapi.testclient import TestClient
from datetime import datetime, timedelta

from fastapi_authkit.auth.manager import AuthManager
from fastapi_authkit.core.config import AuthConfig
from minimal_app import app

# Test configuration
config = AuthConfig(
    secret_key="test-secret-key-for-jwt-testing-12345",
    access_token_expire_minutes=30,
    algorithm="HS256"
)


@pytest.fixture
def auth_manager():
    """Create AuthManager instance for testing."""
    return AuthManager(config)


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


class TestAuthManager:
    """Test AuthManager functionality."""
    
    def test_password_hashing(self, auth_manager):
        """Test password hashing and verification."""
        # Use shorter password to avoid bcrypt 72-byte limit
        password = "test_password_123"[:50]
        
        # Hash password
        hashed = auth_manager.get_password_hash(password)
        
        # Verify correct password
        assert auth_manager.verify_password(password, hashed) is True
        
        # Verify incorrect password
        assert auth_manager.verify_password("wrong_password", hashed) is False
    
    def test_create_access_token(self, auth_manager):
        """Test JWT token creation."""
        payload = {
            "sub": "1",
            "username": "alice",
            "is_active": True
        }
        
        # Create token with default expiration
        token = auth_manager.create_access_token(payload)
        assert isinstance(token, str)
        assert len(token) > 50  # JWT tokens are typically longer
        
        # Create token with custom expiration
        token_custom = auth_manager.create_access_token(payload, expires_minutes=60)
        assert isinstance(token_custom, str)
        assert token != token_custom  # Should be different due to different exp
    
    def test_verify_access_token(self, auth_manager):
        """Test JWT token verification."""
        payload = {
            "sub": "1",
            "username": "alice",
            "is_active": True
        }
        
        # Create and verify valid token
        token = auth_manager.create_access_token(payload)
        decoded_payload = auth_manager.verify_access_token(token)
        
        assert decoded_payload is not None
        assert decoded_payload["sub"] == "1"
        assert decoded_payload["username"] == "alice"
        assert decoded_payload["is_active"] is True
        assert "exp" in decoded_payload  # Expiration should be added
    
    def test_verify_invalid_token(self, auth_manager):
        """Test verification of invalid tokens."""
        # Test completely invalid token
        invalid_token = "invalid.jwt.token"
        result = auth_manager.verify_access_token(invalid_token)
        assert result is None
        
        # Test empty token
        result = auth_manager.verify_access_token("")
        assert result is None
    
    def test_verify_expired_token(self, auth_manager):
        """Test verification of expired tokens."""
        payload = {"sub": "1", "username": "alice"}
        
        # Create token with negative expiration (already expired)
        token = auth_manager.create_access_token(payload, expires_minutes=-1)
        
        result = auth_manager.verify_access_token(token)
        assert result is None
    
    def test_authenticate_hardcoded_user(self, auth_manager):
        """Test hardcoded user authentication."""
        # Test valid credentials
        result = auth_manager.authenticate_hardcoded_user("alice", "secret")
        assert result is not None
        assert result["username"] == "alice"
        assert result["user_id"] == 1
        assert result["is_active"] is True
        
        # Test invalid username
        result = auth_manager.authenticate_hardcoded_user("bob", "secret")
        assert result is None
        
        # Test invalid password
        result = auth_manager.authenticate_hardcoded_user("alice", "wrong_password")
        assert result is None
        
        # Test both invalid
        result = auth_manager.authenticate_hardcoded_user("bob", "wrong_password")
        assert result is None


class TestAuthTokenEndpoint:
    """Test /auth/token endpoint."""
    
    def test_successful_login(self, client):
        """Test successful login with correct credentials."""
        response = client.post(
            "/auth/token",
            data={
                "username": "alice",
                "password": "secret"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Check response structure
        assert "access_token" in data
        assert "token_type" in data
        assert "expires_in" in data
        
        # Check values
        assert data["token_type"] == "bearer"
        assert data["expires_in"] == 30 * 60  # 30 minutes in seconds
        assert isinstance(data["access_token"], str)
        assert len(data["access_token"]) > 50
    
    def test_failed_login_wrong_username(self, client):
        """Test failed login with wrong username."""
        response = client.post(
            "/auth/token",
            data={
                "username": "bob",
                "password": "secret"
            }
        )
        
        assert response.status_code == 401
        data = response.json()
        assert data["detail"] == "Incorrect username or password"
    
    def test_failed_login_wrong_password(self, client):
        """Test failed login with wrong password."""
        response = client.post(
            "/auth/token",
            data={
                "username": "alice",
                "password": "wrong_password"
            }
        )
        
        assert response.status_code == 401
        data = response.json()
        assert data["detail"] == "Incorrect username or password"
    
    def test_missing_credentials(self, client):
        """Test login with missing credentials."""
        # Missing password
        response = client.post(
            "/auth/token",
            data={"username": "alice"}
        )
        assert response.status_code == 422  # Validation error
        
        # Missing username
        response = client.post(
            "/auth/token",
            data={"password": "secret"}
        )
        assert response.status_code == 422  # Validation error


class TestProtectedEndpoint:
    """Test protected endpoint functionality."""
    
    def test_access_with_valid_token(self, client):
        """Test accessing protected endpoint with valid token."""
        # First, get a token
        login_response = client.post(
            "/auth/token",
            data={
                "username": "alice",
                "password": "secret"
            }
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        
        # Access protected endpoint
        response = client.get(
            "/protected",
            headers={"Authorization": f"Bearer {token}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["username"] == "alice"
        assert data["user_id"] == 1
        assert data["is_active"] is True
    
    def test_access_with_invalid_token(self, client):
        """Test accessing protected endpoint with invalid token."""
        response = client.get(
            "/protected",
            headers={"Authorization": "Bearer invalid.jwt.token"}
        )
        
        assert response.status_code == 401
        data = response.json()
        assert data["detail"] == "Could not validate credentials"
    
    def test_access_without_token(self, client):
        """Test accessing protected endpoint without token."""
        response = client.get("/protected")
        
        assert response.status_code == 401


class TestTokenVerificationEndpoint:
    """Test token verification utility endpoint."""
    
    def test_verify_valid_token(self, client):
        """Test verification of valid token."""
        # Get a token
        login_response = client.post(
            "/auth/token",
            data={"username": "alice", "password": "secret"}
        )
        token = login_response.json()["access_token"]
        
        # Verify token
        response = client.get(f"/verify-token?token={token}")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["valid"] is True
        assert "payload" in data
        assert data["payload"]["username"] == "alice"
    
    def test_verify_invalid_token(self, client):
        """Test verification of invalid token."""
        response = client.get("/verify-token?token=invalid.jwt.token")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["valid"] is False
        assert "error" in data


class TestIntegrationWorkflow:
    """Test complete authentication workflow."""
    
    def test_complete_auth_flow(self, client):
        """Test complete authentication workflow from login to protected access."""
        # Step 1: Login and get token
        login_response = client.post(
            "/auth/token",
            data={"username": "alice", "password": "secret"}
        )
        assert login_response.status_code == 200
        token_data = login_response.json()
        token = token_data["access_token"]
        
        # Step 2: Verify token manually
        verify_response = client.get(f"/verify-token?token={token}")
        assert verify_response.status_code == 200
        verify_data = verify_response.json()
        assert verify_data["valid"] is True
        
        # Step 3: Access protected resource
        protected_response = client.get(
            "/protected",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert protected_response.status_code == 200
        protected_data = protected_response.json()
        assert protected_data["username"] == "alice"
        
        # Step 4: Verify payload consistency
        assert verify_data["payload"]["username"] == protected_data["username"]
        assert int(verify_data["payload"]["sub"]) == protected_data["user_id"]