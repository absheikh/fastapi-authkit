"""
Comprehensive tests for SQLModel-based FastAPI AuthKit.

Tests cover:
- User registration with database persistence
- Login workflow with JWT tokens
- Database user verification
- Protected route access
- Token refresh functionality
"""

import pytest
import os
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app_with_db import app, get_session
from app.models.user import User, UserCreate, RefreshToken, UserRole
from app.auth import DatabaseAuthManager, AuthConfig
from app.database.connection import init_database


# Test database setup
@pytest.fixture(name="session")
def session_fixture():
    """Create a test database session"""
    # Create in-memory SQLite database for testing
    engine = create_engine(
        "sqlite://", 
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    
    with Session(engine) as session:
        yield session


@pytest.fixture(name="client")
def client_fixture(session: Session):
    """Create a test client with database dependency override"""
    def get_session_override():
        return session
    
    app.dependency_overrides[get_session] = get_session_override
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


@pytest.fixture(name="auth_manager")
def auth_manager_fixture():
    """Create test auth manager"""
    config = AuthConfig(
        secret_key="test-secret-key-for-testing-only",
        access_token_expire_minutes=30,
        refresh_token_expire_days=1
    )
    return DatabaseAuthManager(config)


@pytest.fixture(name="test_user_data")
def test_user_data_fixture():
    """Test user registration data"""
    return {
        "email": "test@example.com",
        "username": "testuser",
        "password": "testpassword123",
        "role": "user"
    }


class TestUserRegistration:
    """Test user registration functionality"""
    
    def test_register_user_success(self, client: TestClient, session: Session, test_user_data: dict):
        """Test successful user registration"""
        response = client.post("/auth/register", json=test_user_data)
        
        assert response.status_code == 200
        data = response.json()
        
        # Check response data
        assert data["email"] == test_user_data["email"]
        assert data["username"] == test_user_data["username"]
        assert data["is_active"] is True
        assert data["role"] == test_user_data["role"]
        assert "id" in data
        assert "created_at" in data
        
        # Verify user in database
        db_user = session.query(User).filter(User.email == test_user_data["email"]).first()
        assert db_user is not None
        assert db_user.email == test_user_data["email"]
        assert db_user.username == test_user_data["username"]
        assert db_user.is_active is True
        assert db_user.password_hash != test_user_data["password"]  # Should be hashed
    
    def test_register_user_duplicate_email(self, client: TestClient, test_user_data: dict):
        """Test registration with duplicate email"""
        # Register first user
        response1 = client.post("/auth/register", json=test_user_data)
        assert response1.status_code == 200
        
        # Try to register with same email but different username
        duplicate_data = test_user_data.copy()
        duplicate_data["username"] = "differentuser"
        
        response2 = client.post("/auth/register", json=duplicate_data)
        assert response2.status_code == 400
        assert "Email already registered" in response2.json()["detail"]
    
    def test_register_user_duplicate_username(self, client: TestClient, test_user_data: dict):
        """Test registration with duplicate username"""
        # Register first user
        response1 = client.post("/auth/register", json=test_user_data)
        assert response1.status_code == 200
        
        # Try to register with same username but different email
        duplicate_data = test_user_data.copy()
        duplicate_data["email"] = "different@example.com"
        
        response2 = client.post("/auth/register", json=duplicate_data)
        assert response2.status_code == 400
        assert "Username already taken" in response2.json()["detail"]
    
    def test_register_user_invalid_email(self, client: TestClient, test_user_data: dict):
        """Test registration with invalid email format"""
        invalid_data = test_user_data.copy()
        invalid_data["email"] = "invalid-email-format"
        
        response = client.post("/auth/register", json=invalid_data)
        assert response.status_code == 422  # Pydantic validation error
    
    def test_register_user_short_password(self, client: TestClient, test_user_data: dict):
        """Test registration with password too short"""
        invalid_data = test_user_data.copy()
        invalid_data["password"] = "short"
        
        response = client.post("/auth/register", json=invalid_data)
        assert response.status_code == 422  # Pydantic validation error


class TestUserAuthentication:
    """Test user authentication and token management"""
    
    def test_login_success_with_username(self, client: TestClient, test_user_data: dict):
        """Test successful login with username"""
        # Register user first
        client.post("/auth/register", json=test_user_data)
        
        # Login with form data (OAuth2PasswordRequestForm)
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        response = client.post("/auth/token", data=login_data)
        
        assert response.status_code == 200
        data = response.json()
        
        # Check token response
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data
        
        # Tokens should be non-empty strings
        assert len(data["access_token"]) > 0
        assert len(data["refresh_token"]) > 0
    
    def test_login_success_with_email(self, client: TestClient, test_user_data: dict):
        """Test successful login with email"""
        # Register user first
        client.post("/auth/register", json=test_user_data)
        
        # Login with email
        login_data = {
            "username": test_user_data["email"],  # OAuth2 uses 'username' field for email too
            "password": test_user_data["password"]
        }
        response = client.post("/auth/token", data=login_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
    
    def test_login_json_endpoint(self, client: TestClient, test_user_data: dict):
        """Test JSON-based login endpoint"""
        # Register user first
        client.post("/auth/register", json=test_user_data)
        
        # Login with JSON
        login_data = {
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        }
        response = client.post("/auth/login", json=login_data)
        
        assert response.status_code == 200
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
    
    def test_login_wrong_password(self, client: TestClient, test_user_data: dict):
        """Test login with wrong password"""
        # Register user first
        client.post("/auth/register", json=test_user_data)
        
        # Login with wrong password
        login_data = {
            "username": test_user_data["username"],
            "password": "wrongpassword"
        }
        response = client.post("/auth/token", data=login_data)
        
        assert response.status_code == 401
        assert "Incorrect username or password" in response.json()["detail"]
    
    def test_login_nonexistent_user(self, client: TestClient):
        """Test login with nonexistent user"""
        login_data = {
            "username": "nonexistent",
            "password": "password"
        }
        response = client.post("/auth/token", data=login_data)
        
        assert response.status_code == 401
        assert "Incorrect username or password" in response.json()["detail"]


class TestTokenAuthentication:
    """Test JWT token authentication for protected routes"""
    
    def test_protected_route_with_valid_token(self, client: TestClient, test_user_data: dict):
        """Test accessing protected route with valid token"""
        # Register and login
        client.post("/auth/register", json=test_user_data)
        login_response = client.post("/auth/token", data={
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        })
        
        token = login_response.json()["access_token"]
        
        # Access protected route
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/protected", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert test_user_data["username"] in data["message"]
        assert "user_id" in data
        assert "role" in data
    
    def test_user_me_endpoint(self, client: TestClient, test_user_data: dict):
        """Test user info endpoint"""
        # Register and login
        client.post("/auth/register", json=test_user_data)
        login_response = client.post("/auth/token", data={
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        })
        
        token = login_response.json()["access_token"]
        
        # Get user info
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/user/me", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == test_user_data["email"]
        assert data["username"] == test_user_data["username"]
        assert data["is_active"] is True
        assert "id" in data
    
    def test_protected_route_without_token(self, client: TestClient):
        """Test accessing protected route without token"""
        response = client.get("/protected")
        assert response.status_code == 401
    
    def test_protected_route_with_invalid_token(self, client: TestClient):
        """Test accessing protected route with invalid token"""
        headers = {"Authorization": "Bearer invalid-token-12345"}
        response = client.get("/protected", headers=headers)
        assert response.status_code == 401
    
    def test_admin_route_access(self, client: TestClient):
        """Test admin route access control"""
        # Register admin user
        admin_data = {
            "email": "admin@example.com",
            "username": "admin",
            "password": "adminpass123",
            "role": "admin"
        }
        client.post("/auth/register", json=admin_data)
        
        # Login as admin
        login_response = client.post("/auth/token", data={
            "username": "admin",
            "password": "adminpass123"
        })
        token = login_response.json()["access_token"]
        
        # Access admin route
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/admin", headers=headers)
        
        assert response.status_code == 200
        data = response.json()
        assert "admin" in data["message"]
    
    def test_admin_route_non_admin_user(self, client: TestClient, test_user_data: dict):
        """Test admin route access denied for regular user"""
        # Register regular user
        client.post("/auth/register", json=test_user_data)
        
        # Login as regular user
        login_response = client.post("/auth/token", data={
            "username": test_user_data["username"],
            "password": test_user_data["password"]
        })
        token = login_response.json()["access_token"]
        
        # Try to access admin route
        headers = {"Authorization": f"Bearer {token}"}
        response = client.get("/admin", headers=headers)
        
        assert response.status_code == 403
        assert "Admin access required" in response.json()["detail"]


class TestDatabasePersistence:
    """Test database persistence and data integrity"""
    
    def test_user_persistence_after_registration(self, session: Session, auth_manager: DatabaseAuthManager, test_user_data: dict):
        """Test that user data persists correctly in database"""
        user_create = UserCreate(**test_user_data)
        created_user = auth_manager.create_user(session, user_create)
        
        # Verify user was created
        assert created_user.id is not None
        assert created_user.email == test_user_data["email"]
        assert created_user.username == test_user_data["username"]
        assert created_user.is_active is True
        assert created_user.role.value == test_user_data["role"]
        
        # Verify password was hashed
        assert created_user.password_hash != test_user_data["password"]
        assert auth_manager.verify_password(test_user_data["password"], created_user.password_hash)
        
        # Verify timestamps
        assert created_user.created_at is not None
        assert isinstance(created_user.created_at, datetime)
    
    def test_refresh_token_persistence(self, session: Session, auth_manager: DatabaseAuthManager, test_user_data: dict):
        """Test refresh token creation and persistence"""
        # Create user
        user_create = UserCreate(**test_user_data)
        created_user = auth_manager.create_user(session, user_create)
        
        # Create refresh token
        refresh_token = auth_manager.create_refresh_token(session, created_user.id)
        
        # Verify token was created and persisted
        assert refresh_token.id is not None
        assert refresh_token.user_id == created_user.id
        assert refresh_token.token is not None
        assert len(refresh_token.token) > 0
        assert refresh_token.expires_at > datetime.utcnow()
        assert refresh_token.is_revoked is False
        
        # Verify token can be retrieved
        retrieved_token = auth_manager.verify_refresh_token(session, refresh_token.token)
        assert retrieved_token is not None
        assert retrieved_token.id == refresh_token.id
    
    def test_user_authentication_from_database(self, session: Session, auth_manager: DatabaseAuthManager, test_user_data: dict):
        """Test user authentication retrieves correct data from database"""
        # Create user
        user_create = UserCreate(**test_user_data)
        created_user = auth_manager.create_user(session, user_create)
        
        # Authenticate with username
        auth_user = auth_manager.authenticate_user(
            session, 
            test_user_data["username"], 
            test_user_data["password"]
        )
        
        assert auth_user is not None
        assert auth_user.id == created_user.id
        assert auth_user.email == created_user.email
        assert auth_user.username == created_user.username
        
        # Authenticate with email
        auth_user_email = auth_manager.authenticate_user(
            session, 
            test_user_data["email"], 
            test_user_data["password"]
        )
        
        assert auth_user_email is not None
        assert auth_user_email.id == created_user.id


class TestCompleteWorkflow:
    """Test complete registration and login workflow"""
    
    def test_complete_registration_login_workflow(self, client: TestClient, session: Session):
        """Test complete workflow: register -> login -> access protected route"""
        # Step 1: Register user
        user_data = {
            "email": "workflow@example.com",
            "username": "workflowuser",
            "password": "workflow123",
            "role": "user"
        }
        
        register_response = client.post("/auth/register", json=user_data)
        assert register_response.status_code == 200
        user_id = register_response.json()["id"]
        
        # Step 2: Verify user exists in database
        from sqlmodel import select
        db_user = session.exec(select(User).where(User.id == user_id)).first()
        assert db_user is not None
        assert db_user.email == user_data["email"]
        
        # Step 3: Login and get tokens
        login_response = client.post("/auth/token", data={
            "username": user_data["username"],
            "password": user_data["password"]
        })
        assert login_response.status_code == 200
        
        tokens = login_response.json()
        access_token = tokens["access_token"]
        refresh_token_uuid = tokens["refresh_token"]
        
        # Step 4: Verify refresh token in database
        db_refresh_token = session.exec(
            select(RefreshToken).where(RefreshToken.token == refresh_token_uuid)
        ).first()
        assert db_refresh_token is not None
        assert db_refresh_token.user_id == user_id
        assert not db_refresh_token.is_revoked
        
        # Step 5: Access protected route
        headers = {"Authorization": f"Bearer {access_token}"}
        protected_response = client.get("/protected", headers=headers)
        assert protected_response.status_code == 200
        
        protected_data = protected_response.json()
        assert protected_data["user_id"] == user_id
        assert user_data["username"] in protected_data["message"]
        
        # Step 6: Get user info
        user_me_response = client.get("/user/me", headers=headers)
        assert user_me_response.status_code == 200
        
        user_info = user_me_response.json()
        assert user_info["id"] == user_id
        assert user_info["email"] == user_data["email"]
        assert user_info["username"] == user_data["username"]
    
    def test_multiple_users_isolation(self, client: TestClient):
        """Test that multiple users are properly isolated"""
        # Register two users
        user1_data = {
            "email": "user1@example.com",
            "username": "user1",
            "password": "password1",
        }
        user2_data = {
            "email": "user2@example.com",
            "username": "user2",
            "password": "password2",
        }
        
        client.post("/auth/register", json=user1_data)
        client.post("/auth/register", json=user2_data)
        
        # Login both users
        login1 = client.post("/auth/token", data={
            "username": "user1", "password": "password1"
        }).json()
        login2 = client.post("/auth/token", data={
            "username": "user2", "password": "password2"
        }).json()
        
        # Verify tokens give access to correct users
        headers1 = {"Authorization": f"Bearer {login1['access_token']}"}
        headers2 = {"Authorization": f"Bearer {login2['access_token']}"}
        
        me1 = client.get("/user/me", headers=headers1).json()
        me2 = client.get("/user/me", headers=headers2).json()
        
        assert me1["username"] == "user1"
        assert me2["username"] == "user2"
        assert me1["id"] != me2["id"]


if __name__ == "__main__":
    # Run tests with pytest
    pytest.main([__file__, "-v"])