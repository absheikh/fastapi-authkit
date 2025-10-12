"""
Tests for the /me endpoint implementation.

Tests the specific requirements:
1. GET /me without token -> 401 Unauthorized
2. GET /me with valid token -> returns user data
"""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

# Import the FastAPI app and dependencies
import sys
sys.path.append(".")

from app_with_db import app
from app.database import get_session
from app.models.user import User, UserRole
from app.auth.manager import DatabaseAuthManager, AuthConfig


class TestMeEndpoint:
    """Test the /me endpoint specifically"""
    
    @pytest.fixture
    def config(self):
        """Test configuration"""
        return AuthConfig(
            secret_key="test-secret-key-me-endpoint",
            algorithm="HS256", 
            access_token_expire_minutes=30
        )
    
    @pytest.fixture
    def engine(self):
        """Create in-memory SQLite database for testing"""
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        SQLModel.metadata.create_all(engine)
        return engine
    
    @pytest.fixture 
    def session(self, engine):
        """Create database session for testing"""
        with Session(engine) as session:
            yield session
    
    @pytest.fixture
    def client(self, session):
        """Create test client with database session override"""
        def get_session_override():
            return session
            
        app.dependency_overrides[get_session] = get_session_override
        
        with TestClient(app) as client:
            yield client
            
        app.dependency_overrides.clear()
    
    @pytest.fixture
    def sample_user_data(self):
        """Sample user registration data"""
        return {
            "email": "testuser@example.com",
            "username": "testuser",
            "password": "testpass123",
            "role": "user"
        }
    
    def test_me_endpoint_without_token(self, client):
        """Test /me endpoint without authentication token returns 401"""
        response = client.get("/me")
        
        assert response.status_code == 401
        assert response.json()["detail"] == "Not authenticated"
    
    def test_me_endpoint_with_invalid_token(self, client):
        """Test /me endpoint with invalid token returns 401"""
        response = client.get("/me", headers={
            "Authorization": "Bearer invalid-token"
        })
        
        assert response.status_code == 401
        assert "Could not validate credentials" in response.json()["detail"]
    
    def test_me_endpoint_with_valid_token(self, client, sample_user_data):
        """Test /me endpoint with valid token returns user data"""
        # Step 1: Register user
        register_response = client.post("/auth/register", json=sample_user_data)
        assert register_response.status_code == 200
        
        # Step 2: Login to get token
        login_response = client.post("/auth/token", data={
            "username": sample_user_data["username"],
            "password": sample_user_data["password"]
        })
        assert login_response.status_code == 200
        
        token = login_response.json()["access_token"]
        
        # Step 3: Call /me endpoint with token
        response = client.get("/me", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 200
        user_data = response.json()
        
        # Verify returned data
        assert user_data["email"] == sample_user_data["email"]
        assert user_data["username"] == sample_user_data["username"]
        assert user_data["is_active"] is True
        assert user_data["role"] == sample_user_data["role"]
        assert "id" in user_data
        assert "created_at" in user_data
        assert "updated_at" in user_data
        
        # Ensure password is not returned
        assert "password" not in user_data
        assert "password_hash" not in user_data
    
    def test_me_endpoint_with_email_login(self, client, sample_user_data):
        """Test /me endpoint works after login with email instead of username"""
        # Register user
        client.post("/auth/register", json=sample_user_data)
        
        # Login with email
        login_response = client.post("/auth/token", data={
            "username": sample_user_data["email"],  # Using email as username
            "password": sample_user_data["password"]
        })
        assert login_response.status_code == 200
        
        token = login_response.json()["access_token"]
        
        # Call /me endpoint
        response = client.get("/me", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 200
        user_data = response.json()
        assert user_data["email"] == sample_user_data["email"]
        assert user_data["username"] == sample_user_data["username"]
    
    def test_me_endpoint_with_malformed_token(self, client):
        """Test /me endpoint with malformed Bearer token"""
        # Test with missing 'Bearer' prefix
        response = client.get("/me", headers={
            "Authorization": "invalid-format-token"
        })
        
        assert response.status_code == 401
        
        # Test with malformed Bearer format
        response = client.get("/me", headers={
            "Authorization": "Bearer"  # Missing actual token
        })
        
        assert response.status_code == 401
    
    def test_me_endpoint_admin_user(self, client):
        """Test /me endpoint with admin user returns correct role"""
        admin_user_data = {
            "email": "admin@example.com",
            "username": "admin",
            "password": "adminpass123",
            "role": "admin"
        }
        
        # Register admin user
        client.post("/auth/register", json=admin_user_data)
        
        # Login admin user
        login_response = client.post("/auth/token", data={
            "username": admin_user_data["username"],
            "password": admin_user_data["password"]
        })
        
        token = login_response.json()["access_token"]
        
        # Call /me endpoint
        response = client.get("/me", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 200
        user_data = response.json()
        assert user_data["role"] == "admin"
        assert user_data["email"] == admin_user_data["email"]