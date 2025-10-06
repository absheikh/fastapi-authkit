"""
Comprehensive tests for SQLModel-based authentication system.

Tests cover:
- User registration with database persistence
- Login authentication with JWT tokens
- Database user management
- Refresh token functionality
- API endpoint integration
"""

import pytest
import tempfile
import os
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app.models.user import User, UserCreate, UserRole, RefreshToken
from app.auth.manager import DatabaseAuthManager, AuthConfig
from app.database.connection import get_session


class TestDatabaseAuthManager:
    """Test the DatabaseAuthManager with database operations"""
    
    @pytest.fixture
    def config(self):
        """Test configuration"""
        return AuthConfig(
            secret_key="test-secret-key-12345",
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
    def auth_manager(self, config):
        """Create AuthManager instance for testing"""
        return DatabaseAuthManager(config)
    
    @pytest.fixture
    def test_user_data(self):
        """Sample user data for testing"""
        return UserCreate(
            email="test@example.com",
            username="testuser",
            password="testpassword123",
            role=UserRole.USER
        )
    
    def test_password_hashing(self, auth_manager):
        """Test password hashing functionality"""
        password = "testpassword123"
        hashed = auth_manager.get_password_hash(password)
        
        assert hashed != password
        assert len(hashed) == 64  # SHA256 hex length
        assert auth_manager.verify_password(password, hashed)
        assert not auth_manager.verify_password("wrong", hashed)
    
    def test_create_user_success(self, auth_manager, session, test_user_data):
        """Test successful user creation"""
        user = auth_manager.create_user(session, test_user_data)
        
        assert user.id is not None
        assert user.email == test_user_data.email
        assert user.username == test_user_data.username
        assert user.password_hash != test_user_data.password
        assert user.is_active is True
        assert user.role == test_user_data.role
        assert isinstance(user.created_at, datetime)
    
    def test_create_user_duplicate_email(self, auth_manager, session, test_user_data):
        """Test user creation with duplicate email"""
        # Create first user
        auth_manager.create_user(session, test_user_data)
        
        # Try to create user with same email but different username
        duplicate_user = UserCreate(
            email=test_user_data.email,  # Same email
            username="different_username",
            password="password123"
        )
        
        with pytest.raises(ValueError, match="Email already registered"):
            auth_manager.create_user(session, duplicate_user)
    
    def test_create_user_duplicate_username(self, auth_manager, session, test_user_data):
        """Test user creation with duplicate username"""
        # Create first user
        auth_manager.create_user(session, test_user_data)
        
        # Try to create user with same username but different email
        duplicate_user = UserCreate(
            email="different@example.com",
            username=test_user_data.username,  # Same username
            password="password123"
        )
        
        with pytest.raises(ValueError, match="Username already taken"):
            auth_manager.create_user(session, duplicate_user)
    
    def test_authenticate_user_success(self, auth_manager, session, test_user_data):
        """Test successful user authentication"""
        # Create user first
        created_user = auth_manager.create_user(session, test_user_data)
        
        # Authenticate with username
        auth_user = auth_manager.authenticate_user(
            session, 
            test_user_data.username, 
            test_user_data.password
        )
        
        assert auth_user is not None
        assert auth_user.id == created_user.id
        assert auth_user.username == created_user.username
        
        # Authenticate with email
        auth_user_email = auth_manager.authenticate_user(
            session, 
            test_user_data.email, 
            test_user_data.password
        )
        
        assert auth_user_email is not None
        assert auth_user_email.id == created_user.id
    
    def test_authenticate_user_wrong_password(self, auth_manager, session, test_user_data):
        """Test authentication with wrong password"""
        # Create user first
        auth_manager.create_user(session, test_user_data)
        
        # Try to authenticate with wrong password
        auth_user = auth_manager.authenticate_user(
            session, 
            test_user_data.username, 
            "wrongpassword"
        )
        
        assert auth_user is None
    
    def test_authenticate_user_nonexistent(self, auth_manager, session):
        """Test authentication with nonexistent user"""
        auth_user = auth_manager.authenticate_user(
            session, 
            "nonexistent", 
            "password"
        )
        
        assert auth_user is None
    
    def test_authenticate_inactive_user(self, auth_manager, session, test_user_data):
        """Test authentication with inactive user"""
        # Create user and deactivate
        user = auth_manager.create_user(session, test_user_data)
        user.is_active = False
        session.commit()
        
        # Try to authenticate
        auth_user = auth_manager.authenticate_user(
            session, 
            test_user_data.username, 
            test_user_data.password
        )
        
        assert auth_user is None
    
    def test_get_user_by_id(self, auth_manager, session, test_user_data):
        """Test getting user by ID"""
        created_user = auth_manager.create_user(session, test_user_data)
        
        retrieved_user = auth_manager.get_user_by_id(session, created_user.id)
        
        assert retrieved_user is not None
        assert retrieved_user.id == created_user.id
        assert retrieved_user.username == created_user.username
    
    def test_get_user_by_username(self, auth_manager, session, test_user_data):
        """Test getting user by username"""
        created_user = auth_manager.create_user(session, test_user_data)
        
        retrieved_user = auth_manager.get_user_by_username(session, test_user_data.username)
        
        assert retrieved_user is not None
        assert retrieved_user.id == created_user.id
        assert retrieved_user.username == test_user_data.username
    
    def test_get_user_by_email(self, auth_manager, session, test_user_data):
        """Test getting user by email"""
        created_user = auth_manager.create_user(session, test_user_data)
        
        retrieved_user = auth_manager.get_user_by_email(session, test_user_data.email)
        
        assert retrieved_user is not None
        assert retrieved_user.id == created_user.id
        assert retrieved_user.email == test_user_data.email
    
    def test_create_access_token(self, auth_manager):
        """Test JWT access token creation"""
        payload = {"sub": "123", "username": "testuser"}
        token = auth_manager.create_access_token(payload)
        
        assert isinstance(token, str)
        assert len(token) > 0
        
        # Verify token
        decoded = auth_manager.verify_access_token(token)
        assert decoded is not None
        assert decoded["sub"] == "123"
        assert decoded["username"] == "testuser"
        assert decoded["type"] == "access"
        assert "exp" in decoded
    
    def test_create_access_token_with_expiration(self, auth_manager):
        """Test access token with custom expiration"""
        payload = {"sub": "123"}
        token = auth_manager.create_access_token(payload, expires_minutes=60)
        
        decoded = auth_manager.verify_access_token(token)
        assert decoded is not None
        
        # Check expiration is approximately 60 minutes from now
        exp_time = datetime.utcfromtimestamp(decoded["exp"])
        expected_exp = datetime.utcnow() + timedelta(minutes=60)
        diff = abs((exp_time - expected_exp).total_seconds())
        assert diff < 30  # Allow 30 seconds difference
    
    def test_verify_invalid_access_token(self, auth_manager):
        """Test verification of invalid access token"""
        invalid_tokens = [
            "invalid.token.here",
            "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.invalid.signature",
            ""
        ]
        
        for token in invalid_tokens:
            decoded = auth_manager.verify_access_token(token)
            assert decoded is None
    
    def test_create_refresh_token(self, auth_manager, session, test_user_data):
        """Test refresh token creation"""
        user = auth_manager.create_user(session, test_user_data)
        
        refresh_token = auth_manager.create_refresh_token(session, user.id)
        
        assert refresh_token is not None
        assert refresh_token.user_id == user.id
        assert refresh_token.token is not None
        assert len(refresh_token.token) == 36  # UUID4 length with hyphens
        assert not refresh_token.is_revoked
        assert refresh_token.expires_at > datetime.utcnow()
    
    def test_create_refresh_token_revokes_existing(self, auth_manager, session, test_user_data):
        """Test that creating new refresh token revokes existing ones"""
        user = auth_manager.create_user(session, test_user_data)
        
        # Create first refresh token
        first_token = auth_manager.create_refresh_token(session, user.id)
        assert not first_token.is_revoked
        
        # Create second refresh token
        second_token = auth_manager.create_refresh_token(session, user.id)
        
        # Refresh session to get updated data
        session.refresh(first_token)
        
        assert first_token.is_revoked  # First token should be revoked
        assert not second_token.is_revoked  # Second token should be active
    
    def test_verify_refresh_token(self, auth_manager, session, test_user_data):
        """Test refresh token verification"""
        user = auth_manager.create_user(session, test_user_data)
        refresh_token = auth_manager.create_refresh_token(session, user.id)
        
        verified = auth_manager.verify_refresh_token(session, refresh_token.token)
        
        assert verified is not None
        assert verified.id == refresh_token.id
        assert verified.user_id == user.id
    
    def test_verify_invalid_refresh_token(self, auth_manager, session):
        """Test verification of invalid refresh token"""
        verified = auth_manager.verify_refresh_token(session, "invalid-token-uuid")
        assert verified is None
    
    def test_verify_revoked_refresh_token(self, auth_manager, session, test_user_data):
        """Test verification of revoked refresh token"""
        user = auth_manager.create_user(session, test_user_data)
        refresh_token = auth_manager.create_refresh_token(session, user.id)
        
        # Revoke token
        refresh_token.is_revoked = True
        session.commit()
        
        verified = auth_manager.verify_refresh_token(session, refresh_token.token)
        assert verified is None
    
    def test_verify_expired_refresh_token(self, auth_manager, session, test_user_data):
        """Test verification of expired refresh token"""
        user = auth_manager.create_user(session, test_user_data)
        refresh_token = auth_manager.create_refresh_token(session, user.id)
        
        # Manually expire token
        refresh_token.expires_at = datetime.utcnow() - timedelta(days=1)
        session.commit()
        
        verified = auth_manager.verify_refresh_token(session, refresh_token.token)
        assert verified is None
        
        # Check that expired token is automatically revoked
        session.refresh(refresh_token)
        assert refresh_token.is_revoked
    
    def test_revoke_refresh_token(self, auth_manager, session, test_user_data):
        """Test manual refresh token revocation"""
        user = auth_manager.create_user(session, test_user_data)
        refresh_token = auth_manager.create_refresh_token(session, user.id)
        
        result = auth_manager.revoke_refresh_token(session, refresh_token.token)
        assert result is True
        
        session.refresh(refresh_token)
        assert refresh_token.is_revoked
    
    def test_revoke_nonexistent_refresh_token(self, auth_manager, session):
        """Test revocation of nonexistent refresh token"""
        result = auth_manager.revoke_refresh_token(session, "nonexistent-token")
        assert result is False