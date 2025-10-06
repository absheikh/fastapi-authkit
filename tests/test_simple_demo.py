"""Test simple FastAPI authentication endpoints."""

import pytest
from fastapi.testclient import TestClient

from simple_demo import app, auth_manager


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


class TestSimpleAuthEndpoints:
    """Test authentication endpoints."""
    
    def test_root_endpoint(self, client):
        """Test root endpoint returns app information."""
        response = client.get("/")
        assert response.status_code == 200
        
        data = response.json()
        assert "message" in data
        assert "version" in data
        assert "available_endpoints" in data
        assert "test_credentials" in data
        assert data["test_credentials"]["username"] == "alice"
        assert "instructions" in data
    
    def test_login_success(self, client):
        """Test successful login with correct credentials."""
        response = client.post(
            "/auth/token",
            data={"username": "alice", "password": "secret"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "access_token" in data
        assert "token_type" in data
        assert "expires_in" in data
        assert data["token_type"] == "bearer"
        assert isinstance(data["access_token"], str)
        assert len(data["access_token"]) > 0
        
        # Verify the token can be decoded
        token = data["access_token"]
        decoded = auth_manager.verify_access_token(token)
        assert decoded is not None
        assert decoded["username"] == "alice"
    
    def test_login_wrong_username(self, client):
        """Test login with wrong username."""
        response = client.post(
            "/auth/token",
            data={"username": "bob", "password": "secret"}
        )
        assert response.status_code == 401
        
        data = response.json()
        assert "detail" in data
        assert "Incorrect username or password" in data["detail"]
    
    def test_login_wrong_password(self, client):
        """Test login with wrong password."""
        response = client.post(
            "/auth/token",
            data={"username": "alice", "password": "wrong"}
        )
        assert response.status_code == 401
        
        data = response.json()
        assert "detail" in data
        assert "Incorrect username or password" in data["detail"]
    
    def test_login_missing_credentials(self, client):
        """Test login without credentials."""
        response = client.post("/auth/token", data={})
        assert response.status_code == 422  # Validation error
    
    def test_protected_route_with_valid_token(self, client):
        """Test accessing protected route with valid token."""
        # First, get a token
        login_response = client.post(
            "/auth/token",
            data={"username": "alice", "password": "secret"}
        )
        token = login_response.json()["access_token"]
        
        # Access protected route
        response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["username"] == "alice"
        assert data["email"] == "alice@example.com"
        assert data["full_name"] == "Alice Smith"
        assert data["disabled"] is False
    
    def test_protected_route_without_token(self, client):
        """Test accessing protected route without token."""
        response = client.get("/auth/me")
        assert response.status_code == 401
        
        data = response.json()
        assert "detail" in data
        assert "Not authenticated" in data["detail"]
    
    def test_protected_route_with_invalid_token(self, client):
        """Test accessing protected route with invalid token."""
        response = client.get(
            "/auth/me",
            headers={"Authorization": "Bearer invalid_token"}
        )
        assert response.status_code == 401
        
        data = response.json()
        assert "detail" in data
        assert "Could not validate credentials" in data["detail"]
    
    def test_protected_example_route(self, client):
        """Test the example protected route."""
        # Get token
        login_response = client.post(
            "/auth/token",
            data={"username": "alice", "password": "secret"}
        )
        token = login_response.json()["access_token"]
        
        # Access protected route
        response = client.get(
            "/protected",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "message" in data
        assert "Alice Smith" in data["message"]
        assert data["user"] == "alice"
        assert data["email"] == "alice@example.com"
        assert data["access_granted"] is True
    
    def test_public_route(self, client):
        """Test public route (no authentication required)."""
        response = client.get("/public")
        assert response.status_code == 200
        
        data = response.json()
        assert data["access"] == "public"
        assert "message" in data
        assert "info" in data
    
    def test_token_expiration_format(self, client):
        """Test token response format and expiration."""
        response = client.post(
            "/auth/token",
            data={"username": "alice", "password": "secret"}
        )
        data = response.json()
        
        # Check expires_in is in seconds (30 minutes = 1800 seconds)
        assert data["expires_in"] == 1800
        
        # Verify token structure (JWT has 3 parts separated by dots)
        token_parts = data["access_token"].split(".")
        assert len(token_parts) == 3
    
    def test_complete_auth_flow(self, client):
        """Test complete authentication flow."""
        # 1. Try to access protected route without token (should fail)
        response = client.get("/protected")
        assert response.status_code == 401
        
        # 2. Login to get token
        login_response = client.post(
            "/auth/token",
            data={"username": "alice", "password": "secret"}
        )
        assert login_response.status_code == 200
        token = login_response.json()["access_token"]
        
        # 3. Use token to access protected route (should succeed)
        protected_response = client.get(
            "/protected",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert protected_response.status_code == 200
        
        # 4. Get user info with token
        me_response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert me_response.status_code == 200
        user_data = me_response.json()
        assert user_data["username"] == "alice"
    
    def test_token_verification_consistency(self, client):
        """Test that API token verification matches AuthManager."""
        # Get token from API
        login_response = client.post(
            "/auth/token",
            data={"username": "alice", "password": "secret"}
        )
        api_token = login_response.json()["access_token"]
        
        # Verify token using AuthManager directly
        decoded = auth_manager.verify_access_token(api_token)
        assert decoded is not None
        assert decoded["username"] == "alice"
        
        # Verify token works in API
        api_response = client.get(
            "/auth/me",
            headers={"Authorization": f"Bearer {api_token}"}
        )
        assert api_response.status_code == 200
        api_user = api_response.json()
        
        # Both should return consistent user information
        assert api_user["username"] == decoded["username"]
        assert api_user["email"] == decoded["email"]