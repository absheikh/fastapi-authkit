"""
Tests for role-based access control functionality.

Tests cover:
- Regular user accessing admin endpoint -> 403
- Admin user accessing admin endpoint -> 200
- Role-specific endpoints and access patterns
- Multi-role endpoints
- Edge cases and error handling
"""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

import sys
sys.path.append(".")

from app_with_db import app
from app.database import get_session
from app.models.user import User, UserRole
from app.auth.manager import DatabaseAuthManager, AuthConfig


class TestRoleBasedAccess:
    """Test role-based access control functionality"""
    
    @pytest.fixture
    def config(self):
        """Test configuration"""
        return AuthConfig(
            secret_key="test-secret-key-role-based-12345",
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
        """Create FastAPI test client with dependency override"""
        def get_session_override():
            return session
            
        app.dependency_overrides[get_session] = get_session_override
        client = TestClient(app)
        yield client
        app.dependency_overrides.clear()
    
    @pytest.fixture
    def auth_manager(self, config):
        """Create auth manager for testing"""
        return DatabaseAuthManager(config)
    
    @pytest.fixture
    def regular_user_data(self):
        """Sample regular user data"""
        return {
            "email": "user@example.com",
            "username": "regularuser", 
            "password": "userpass123",
            "role": "user"
        }
    
    @pytest.fixture
    def admin_user_data(self):
        """Sample admin user data"""
        return {
            "email": "admin@example.com",
            "username": "adminuser", 
            "password": "adminpass123",
            "role": "admin"
        }
    
    @pytest.fixture
    def moderator_user_data(self):
        """Sample moderator user data"""
        return {
            "email": "moderator@example.com",
            "username": "moderatoruser", 
            "password": "modpass123",
            "role": "moderator"
        }
    
    def register_and_get_token(self, client, user_data):
        """Helper method to register user and get auth token"""
        # Register user
        register_response = client.post("/auth/register", json=user_data)
        assert register_response.status_code == 200
        
        # Login to get token
        login_response = client.post("/auth/token", data={
            "username": user_data["username"],
            "password": user_data["password"]
        })
        assert login_response.status_code == 200
        
        return login_response.json()["access_token"]
    
    def test_regular_user_access_admin_endpoint_gets_403(self, client, regular_user_data):
        """Test regular user accessing admin endpoint returns 403"""
        token = self.register_and_get_token(client, regular_user_data)
        
        response = client.get("/admin", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 403
        assert "Access denied" in response.json()["detail"]
        assert "Required role: admin" in response.json()["detail"]
        assert "current role: user" in response.json()["detail"]
    
    def test_admin_user_access_admin_endpoint_gets_200(self, client, admin_user_data):
        """Test admin user accessing admin endpoint returns 200"""
        token = self.register_and_get_token(client, admin_user_data)
        
        response = client.get("/admin", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["user_role"] == "admin"
        assert "admin_data" in data
        assert "Welcome admin" in data["message"]
    
    def test_moderator_user_access_moderator_endpoint_gets_200(self, client, moderator_user_data):
        """Test moderator user accessing moderator endpoint returns 200"""
        token = self.register_and_get_token(client, moderator_user_data)
        
        response = client.get("/moderator", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["user_role"] == "moderator"
        assert "moderator_data" in data
        assert "Welcome moderator" in data["message"]
    
    def test_regular_user_access_moderator_endpoint_gets_403(self, client, regular_user_data):
        """Test regular user accessing moderator endpoint returns 403"""
        token = self.register_and_get_token(client, regular_user_data)
        
        response = client.get("/moderator", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 403
        assert "Access denied" in response.json()["detail"]
        assert "Required role: moderator" in response.json()["detail"]
    
    def test_admin_access_multi_role_endpoint_gets_200(self, client, admin_user_data):
        """Test admin user accessing admin-or-moderator endpoint returns 200"""
        token = self.register_and_get_token(client, admin_user_data)
        
        response = client.get("/admin-or-moderator", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["user_role"] == "admin"
        assert "privileged_data" in data
    
    def test_moderator_access_multi_role_endpoint_gets_200(self, client, moderator_user_data):
        """Test moderator user accessing admin-or-moderator endpoint returns 200"""
        token = self.register_and_get_token(client, moderator_user_data)
        
        response = client.get("/admin-or-moderator", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["user_role"] == "moderator"
        assert "privileged_data" in data
    
    def test_regular_user_access_multi_role_endpoint_gets_403(self, client, regular_user_data):
        """Test regular user accessing admin-or-moderator endpoint returns 403"""
        token = self.register_and_get_token(client, regular_user_data)
        
        response = client.get("/admin-or-moderator", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 403
        assert "Access denied" in response.json()["detail"]
        assert "Required roles: ['admin', 'moderator']" in response.json()["detail"]
    
    def test_regular_user_access_user_only_endpoint_gets_200(self, client, regular_user_data):
        """Test regular user accessing user-only endpoint returns 200"""
        token = self.register_and_get_token(client, regular_user_data)
        
        response = client.get("/user-only", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["user_role"] == "user"
        assert "user_data" in data
        assert "Welcome regular user" in data["message"]
    
    def test_admin_access_user_only_endpoint_gets_403(self, client, admin_user_data):
        """Test admin user accessing user-only endpoint returns 403"""
        token = self.register_and_get_token(client, admin_user_data)
        
        response = client.get("/user-only", headers={
            "Authorization": f"Bearer {token}"
        })
        
        assert response.status_code == 403
        assert "Access denied" in response.json()["detail"]
        assert "Required role: user" in response.json()["detail"]
        assert "current role: admin" in response.json()["detail"]
    
    def test_all_roles_can_access_protected_endpoint(self, client, regular_user_data, admin_user_data, moderator_user_data):
        """Test all roles can access the general protected endpoint"""
        # Test regular user
        user_token = self.register_and_get_token(client, regular_user_data)
        response = client.get("/protected", headers={"Authorization": f"Bearer {user_token}"})
        assert response.status_code == 200
        assert response.json()["role"] == "user"
        
        # Test admin user
        admin_token = self.register_and_get_token(client, admin_user_data)
        response = client.get("/protected", headers={"Authorization": f"Bearer {admin_token}"})
        assert response.status_code == 200
        assert response.json()["role"] == "admin"
        
        # Test moderator user
        mod_token = self.register_and_get_token(client, moderator_user_data)
        response = client.get("/protected", headers={"Authorization": f"Bearer {mod_token}"})
        assert response.status_code == 200
        assert response.json()["role"] == "moderator"
    
    def test_role_based_users_list_endpoint(self, client, admin_user_data, regular_user_data):
        """Test that only admins can access the users list endpoint"""
        # Admin should be able to access
        admin_token = self.register_and_get_token(client, admin_user_data)
        response = client.get("/users", headers={"Authorization": f"Bearer {admin_token}"})
        assert response.status_code == 200
        assert isinstance(response.json(), list)
        
        # Regular user should get 403
        user_token = self.register_and_get_token(client, regular_user_data)
        response = client.get("/users", headers={"Authorization": f"Bearer {user_token}"})
        assert response.status_code == 403
    
    def test_role_enum_validation(self, client):
        """Test that role validation works correctly during registration"""
        # Valid role
        valid_user = {
            "email": "valid@example.com",
            "username": "validuser", 
            "password": "validpass123",
            "role": "user"
        }
        response = client.post("/auth/register", json=valid_user)
        assert response.status_code == 200
        
        # Invalid role should be handled by pydantic validation
        invalid_user = {
            "email": "invalid@example.com",
            "username": "invaliduser", 
            "password": "invalidpass123",
            "role": "invalid_role"
        }
        response = client.post("/auth/register", json=invalid_user)
        # This should fail at the pydantic validation level
        assert response.status_code == 422
    
    def test_no_token_access_role_protected_endpoints_gets_401(self, client):
        """Test accessing role-protected endpoints without token returns 401"""
        endpoints = ["/admin", "/moderator", "/admin-or-moderator", "/user-only"]
        
        for endpoint in endpoints:
            response = client.get(endpoint)
            assert response.status_code == 401
            assert response.json()["detail"] == "Not authenticated"


class TestRoleBasedAccessEdgeCases:
    """Test edge cases for role-based access control"""
    
    @pytest.fixture
    def config(self):
        return AuthConfig(
            secret_key="test-secret-key-edge-cases-12345",
            algorithm="HS256", 
            access_token_expire_minutes=30
        )
    
    @pytest.fixture
    def engine(self):
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        SQLModel.metadata.create_all(engine)
        return engine
    
    @pytest.fixture 
    def session(self, engine):
        with Session(engine) as session:
            yield session
    
    @pytest.fixture
    def client(self, session):
        def get_session_override():
            return session
            
        app.dependency_overrides[get_session] = get_session_override
        client = TestClient(app)
        yield client
        app.dependency_overrides.clear()
    
    def test_case_insensitive_role_matching(self, client):
        """Test that role matching works with different cases"""
        # Register user with uppercase role (should be normalized)
        user_data = {
            "email": "case@example.com",
            "username": "caseuser", 
            "password": "casepass123",
            "role": "ADMIN"  # Uppercase
        }
        
        register_response = client.post("/auth/register", json=user_data)
        # This might fail due to enum validation, but let's test the behavior
        
        if register_response.status_code == 200:
            # Login and test access
            login_response = client.post("/auth/token", data={
                "username": user_data["username"],
                "password": user_data["password"]
            })
            assert login_response.status_code == 200
            token = login_response.json()["access_token"]
            
            response = client.get("/admin", headers={"Authorization": f"Bearer {token}"})
            assert response.status_code == 200
        else:
            # Expected to fail due to enum validation
            assert register_response.status_code == 422