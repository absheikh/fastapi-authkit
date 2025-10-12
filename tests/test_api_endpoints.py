"""
API Integration tests for SQLModel-based authentication endpoints.

Tests cover:
- User registration endpoint
- Login authentication endpoint  
- Protected routes with database authentication
- Token validation and refresh
- Complete workflow integration
"""

import pytest
import tempfile
import os
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

# Import the FastAPI app and dependencies
import sys
sys.path.append(".")

from app.models.user import User, UserRole
from app.auth.manager import DatabaseAuthManager, AuthConfig


class TestAPIEndpoints:
    """Test FastAPI endpoints with database integration"""
    
    @pytest.fixture
    def config(self):
        """Test configuration"""
        return AuthConfig(
            secret_key="test-secret-key-api-12345",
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
    def override_get_session(self, engine):
        """Override database session for testing"""
        def _get_session():
            with Session(engine) as session:
                yield session
        return _get_session
    
    @pytest.fixture
    def client(self, override_get_session, config):
        """Create test client with overridden dependencies"""
        # Import here to avoid circular imports
        from app_with_db import app
        from app.database import get_session
        from app.auth.manager import DatabaseAuthManager
        
        # Override dependencies
        app.dependency_overrides[get_session] = override_get_session
        
        # Create test client
        client = TestClient(app)
        yield client
        
        # Clean up
        app.dependency_overrides.clear()
    
    @pytest.fixture
    def sample_user_data(self):
        """Sample user registration data"""
        return {
            "email": "test@example.com",
            "username": "testuser",
            "password": "testpassword123",
            "role": "user"
        }
    
    def test_root_endpoint(self, client):
        """Test root endpoint returns correct information"""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "FastAPI AuthKit with SQLModel" in data["message"]
        assert "endpoints" in data
        assert data["endpoints"]["register"] == "POST /auth/register"
    
    def test_public_endpoint(self, client):
        """Test public endpoint accessibility"""
        response = client.get("/public")
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "public route" in data["message"].lower()
    
    def test_register_user_success(self, client, sample_user_data):
        """Test successful user registration"""
        response = client.post("/auth/register", json=sample_user_data)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["email"] == sample_user_data["email"]
        assert data["username"] == sample_user_data["username"]
        assert "password" not in data  # Password should not be returned
        assert "password_hash" not in data  # Password hash should not be returned
        assert data["is_active"] is True
        assert data["role"] == sample_user_data["role"]
        assert "id" in data
        assert "created_at" in data
    
    def test_register_user_duplicate_email(self, client, sample_user_data):
        """Test registration with duplicate email"""
        # Register first user
        client.post("/auth/register", json=sample_user_data)
        
        # Try to register with same email but different username
        duplicate_data = sample_user_data.copy()
        duplicate_data["username"] = "different_username"
        
        response = client.post("/auth/register", json=duplicate_data)
        
        assert response.status_code == 400
        assert "Email already registered" in response.json()["detail"]
    
    def test_register_user_duplicate_username(self, client, sample_user_data):
        """Test registration with duplicate username"""
        # Register first user
        client.post("/auth/register", json=sample_user_data)
        
        # Try to register with same username but different email
        duplicate_data = sample_user_data.copy()
        duplicate_data["email"] = "different@example.com"
        
        response = client.post("/auth/register", json=duplicate_data)
        
        assert response.status_code == 400
        assert "Username already taken" in response.json()["detail"]
    
    def test_register_user_invalid_email(self, client, sample_user_data):
        """Test registration with invalid email"""
        invalid_data = sample_user_data.copy()
        invalid_data["email"] = "invalid-email"
        
        response = client.post("/auth/register", json=invalid_data)
        
        assert response.status_code == 422  # Validation error
    
    def test_register_user_short_password(self, client, sample_user_data):
        """Test registration with short password"""
        invalid_data = sample_user_data.copy()
        invalid_data["password"] = "123"  # Too short
        
        response = client.post("/auth/register", json=invalid_data)
        
        assert response.status_code == 422  # Validation error
    
    def test_login_success_form_data(self, client, sample_user_data):
        """Test successful login with form data"""
        # Register user first
        client.post("/auth/register", json=sample_user_data)
        
        # Login with username
        response = client.post("/auth/token", data={
            "username": sample_user_data["username"],
            "password": sample_user_data["password"]
        })
        
        assert response.status_code == 200
        data = response.json()
        
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data
        assert isinstance(data["expires_in"], int)
        assert len(data["access_token"]) > 0
        assert len(data["refresh_token"]) == 36  # UUID4 length
    
    def test_login_success_with_email(self, client, sample_user_data):
        """Test successful login using email instead of username"""
        # Register user first
        client.post("/auth/register", json=sample_user_data)
        
        # Login with email
        response = client.post("/auth/token", data={
            "username": sample_user_data["email"],  # Using email as username
            "password": sample_user_data["password"]
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
    
    def test_login_json_format(self, client, sample_user_data):
        """Test login with JSON format endpoint"""
        # Register user first
        client.post("/auth/register", json=sample_user_data)
        
        # Login with JSON
        response = client.post("/auth/login", json={
            "username": sample_user_data["username"],
            "password": sample_user_data["password"]
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
    
    def test_login_wrong_password(self, client, sample_user_data):
        """Test login with wrong password"""
        # Register user first
        client.post("/auth/register", json=sample_user_data)
        
        # Try to login with wrong password
        response = client.post("/auth/token", data={
            "username": sample_user_data["username"],
            "password": "wrongpassword"
        })
        
        assert response.status_code == 401
        assert "Incorrect username or password" in response.json()["detail"]
    
    def test_login_nonexistent_user(self, client):
        """Test login with nonexistent user"""
        response = client.post("/auth/token", data={
            "username": "nonexistent",
            "password": "password"
        })
        
        assert response.status_code == 401
        assert "Incorrect username or password" in response.json()["detail"]
    
    def test_protected_route_with_valid_token(self, client, sample_user_data):
        """Test protected route with valid JWT token"""
        # Register and login user
        client.post("/auth/register", json=sample_user_data)
        login_response = client.post("/auth/token", data={
            "username": sample_user_data["username"],
            "password": sample_user_data["password"]
        })
        
        token = login_response.json()["access_token"]
        
        # Access protected route
        response = client.get("/protected", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert sample_user_data["username"] in data["message"]
        assert data["user_id"] is not None
        assert data["role"] == "user"
    
    def test_protected_route_without_token(self, client):
        """Test protected route without token"""
        response = client.get("/protected")
        
        assert response.status_code == 401
        assert "Not authenticated" in response.json()["detail"]
    
    def test_protected_route_invalid_token(self, client):
        """Test protected route with invalid token"""
        response = client.get("/protected", headers={
            "Authorization": "Bearer invalid-token-12345"
        })
        
        assert response.status_code == 401
        assert "Could not validate credentials" in response.json()["detail"]
    
    def test_user_me_endpoint(self, client, sample_user_data):
        """Test user info endpoint"""
        # Register and login user
        client.post("/auth/register", json=sample_user_data)
        login_response = client.post("/auth/token", data={
            "username": sample_user_data["username"],
            "password": sample_user_data["password"]
        })
        
        token = login_response.json()["access_token"]
        
        # Get user info
        response = client.get("/user/me", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["email"] == sample_user_data["email"]
        assert data["username"] == sample_user_data["username"]
        assert data["is_active"] is True
        assert data["role"] == sample_user_data["role"]
        assert "id" in data
        assert "created_at" in data
    
    def test_complete_registration_login_workflow(self, client, sample_user_data):
        """Test complete user registration and login workflow"""
        # Step 1: Register user
        register_response = client.post("/auth/register", json=sample_user_data)
        assert register_response.status_code == 200
        user_data = register_response.json()
        
        # Step 2: Login user
        login_response = client.post("/auth/token", data={
            "username": sample_user_data["username"], 
            "password": sample_user_data["password"]
        })
        assert login_response.status_code == 200
        token_data = login_response.json()
        
        # Step 3: Access protected resource
        protected_response = client.get("/protected", headers={
            "Authorization": f"Bearer {token_data['access_token']}"
        })
        assert protected_response.status_code == 200
        
        # Step 4: Get user info
        me_response = client.get("/user/me", headers={
            "Authorization": f"Bearer {token_data['access_token']}"
        })
        assert me_response.status_code == 200
        me_data = me_response.json()
        
        # Verify data consistency across endpoints
        assert user_data["id"] == me_data["id"]
        assert user_data["username"] == me_data["username"]
        assert user_data["email"] == me_data["email"]
    
    def test_admin_route_as_regular_user(self, client, sample_user_data):
        """Test admin route access as regular user"""
        # Register and login regular user
        client.post("/auth/register", json=sample_user_data)
        login_response = client.post("/auth/token", data={
            "username": sample_user_data["username"],
            "password": sample_user_data["password"]
        })
        
        token = login_response.json()["access_token"]
        
        # Try to access admin route
        response = client.get("/admin", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 403
        assert "Access denied" in response.json()["detail"]
        assert "Required role: admin" in response.json()["detail"]
    
    def test_admin_route_as_admin_user(self, client):
        """Test admin route access as admin user"""
        admin_data = {
            "email": "admin@example.com",
            "username": "adminuser", 
            "password": "adminpassword123",
            "role": "admin"
        }
        
        # Register and login admin user
        client.post("/auth/register", json=admin_data)
        login_response = client.post("/auth/token", data={
            "username": admin_data["username"],
            "password": admin_data["password"]
        })
        
        token = login_response.json()["access_token"]
        
        # Access admin route
        response = client.get("/admin", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "Welcome admin" in data["message"]
        assert data["user_role"] == "admin"
    
    def test_list_users_as_admin(self, client, sample_user_data):
        """Test user listing endpoint as admin"""
        # Register regular user
        client.post("/auth/register", json=sample_user_data)
        
        # Register admin user
        admin_data = {
            "email": "admin@example.com",
            "username": "adminuser",
            "password": "adminpassword123", 
            "role": "admin"
        }
        client.post("/auth/register", json=admin_data)
        
        # Login as admin
        login_response = client.post("/auth/token", data={
            "username": admin_data["username"],
            "password": admin_data["password"]
        })
        
        token = login_response.json()["access_token"]
        
        # List users
        response = client.get("/users", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 200
        users = response.json()
        
        assert isinstance(users, list)
        assert len(users) == 2  # Regular user + admin user
        
        # Check user data structure
        for user in users:
            assert "id" in user
            assert "username" in user
            assert "email" in user
            assert "is_active" in user
            assert "role" in user
            assert "password_hash" not in user  # Should not expose password hash