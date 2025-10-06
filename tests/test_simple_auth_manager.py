"""Test simple AuthManager functionality."""

import pytest
from datetime import datetime, timedelta

from fastapi_authkit.core.config import AuthConfig
from simple_auth_manager import AuthManager


@pytest.fixture
def config():
    """Create test configuration."""
    return AuthConfig(
        secret_key="test-secret-key-for-testing-only",
        algorithm="HS256",
        access_token_expire_minutes=30,
    )


@pytest.fixture
def auth_manager(config):
    """Create AuthManager instance."""
    return AuthManager(config)


class TestSimpleAuthManager:
    """Test SimpleAuthManager functionality."""
    
    def test_password_hashing(self, auth_manager):
        """Test password hashing and verification."""
        password = "test_password"
        hashed = auth_manager.get_password_hash(password)
        
        # Hash should be different from password
        assert hashed != password
        
        # Should verify correctly
        assert auth_manager.verify_password(password, hashed) is True
        
        # Should not verify wrong password
        assert auth_manager.verify_password("wrong_password", hashed) is False
    
    def test_authenticate_user_success(self, auth_manager):
        """Test successful user authentication."""
        user = auth_manager.authenticate_user("alice", "secret")
        
        assert user is not None
        assert user["username"] == "alice"
        assert user["email"] == "alice@example.com"
        assert user["full_name"] == "Alice Smith"
        assert user["disabled"] is False
    
    def test_authenticate_user_wrong_username(self, auth_manager):
        """Test authentication with wrong username."""
        user = auth_manager.authenticate_user("bob", "secret")
        assert user is None
    
    def test_authenticate_user_wrong_password(self, auth_manager):
        """Test authentication with wrong password."""
        user = auth_manager.authenticate_user("alice", "wrong_password")
        assert user is None
    
    def test_create_access_token(self, auth_manager):
        """Test access token creation."""
        payload = {"sub": "alice", "username": "alice"}
        token = auth_manager.create_access_token(payload)
        
        assert isinstance(token, str)
        assert len(token) > 0
        assert "." in token  # JWT tokens have dots
    
    def test_create_access_token_with_expiration(self, auth_manager):
        """Test access token creation with custom expiration."""
        payload = {"sub": "alice", "username": "alice"}
        token = auth_manager.create_access_token(payload, expires_minutes=60)
        
        # Verify token contains correct expiration
        decoded = auth_manager.verify_access_token(token)
        assert decoded is not None
        
        # Check expiration is approximately 60 minutes from now
        exp_timestamp = decoded.get("exp")
        current_time = datetime.utcnow()
        expected_exp = current_time + timedelta(minutes=60)
        actual_exp = datetime.utcfromtimestamp(exp_timestamp)
        
        # Allow 30 seconds difference for test execution time
        diff = abs((actual_exp - expected_exp).total_seconds())
        assert diff < 30
    
    def test_verify_access_token_valid(self, auth_manager):
        """Test verification of valid access token."""
        payload = {
            "sub": "alice", 
            "username": "alice",
            "email": "alice@example.com"
        }
        token = auth_manager.create_access_token(payload)
        
        decoded = auth_manager.verify_access_token(token)
        
        assert decoded is not None
        assert decoded["sub"] == "alice"
        assert decoded["username"] == "alice"
        assert decoded["email"] == "alice@example.com"
        assert "exp" in decoded
    
    def test_verify_access_token_invalid(self, auth_manager):
        """Test verification of invalid access token."""
        invalid_token = "invalid.jwt.token"
        decoded = auth_manager.verify_access_token(invalid_token)
        assert decoded is None
    
    def test_verify_access_token_expired(self, auth_manager):
        """Test verification of expired access token."""
        payload = {"sub": "alice", "username": "alice"}
        
        # Create token that expires immediately
        token = auth_manager.create_access_token(payload, expires_minutes=-1)
        
        # Should be None because token is expired
        decoded = auth_manager.verify_access_token(token)
        assert decoded is None
    
    def test_get_user_exists(self, auth_manager):
        """Test getting existing user."""
        user = auth_manager.get_user("alice")
        
        assert user is not None
        assert user["username"] == "alice"
        assert user["email"] == "alice@example.com"
    
    def test_get_user_not_exists(self, auth_manager):
        """Test getting non-existent user."""
        user = auth_manager.get_user("nonexistent")
        assert user is None
    
    def test_token_roundtrip(self, auth_manager):
        """Test complete token creation and verification cycle."""
        # Create payload
        original_payload = {
            "sub": "alice",
            "username": "alice", 
            "email": "alice@example.com",
            "role": "user"
        }
        
        # Create token
        token = auth_manager.create_access_token(original_payload)
        
        # Verify token
        decoded_payload = auth_manager.verify_access_token(token)
        
        # Check all original data is preserved
        assert decoded_payload is not None
        assert decoded_payload["sub"] == original_payload["sub"]
        assert decoded_payload["username"] == original_payload["username"]
        assert decoded_payload["email"] == original_payload["email"]
        assert decoded_payload["role"] == original_payload["role"]
        assert "exp" in decoded_payload
    
    def test_different_secrets_produce_different_tokens(self):
        """Test that different secret keys produce different tokens."""
        config1 = AuthConfig(secret_key="secret1")
        config2 = AuthConfig(secret_key="secret2")
        
        auth1 = AuthManager(config1)
        auth2 = AuthManager(config2)
        
        payload = {"sub": "alice"}
        
        token1 = auth1.create_access_token(payload)
        token2 = auth2.create_access_token(payload)
        
        # Tokens should be different
        assert token1 != token2
        
        # Token created with auth1 should not verify with auth2
        assert auth2.verify_access_token(token1) is None
        assert auth1.verify_access_token(token2) is None