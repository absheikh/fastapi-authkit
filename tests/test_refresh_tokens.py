"""
Test refresh token functionality.

Tests the complete refresh token workflow:
- Login creates refresh token
- Refresh endpoint validates token and issues new access token
- Revoke endpoint invalidates refresh tokens
- Database persistence and JTI management
"""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select
from datetime import datetime, timedelta

from app_with_db import app
from app.models.user import User, RefreshToken, UserCreate
from app.database import get_session
from app.auth import DatabaseAuthManager, AuthConfig


@pytest.fixture
def auth_manager():
    """Create auth manager for testing."""
    config = AuthConfig()
    return DatabaseAuthManager(config)


@pytest.fixture
def test_user(session: Session, auth_manager: DatabaseAuthManager):
    """Create a test user."""
    user_data = UserCreate(
        username="testuser",
        email="test@example.com",
        password="testpass123"
    )
    user = auth_manager.create_user(session, user_data)
    return user


class TestRefreshTokenWorkflow:
    """Test the complete refresh token workflow."""
    
    def test_login_creates_refresh_token(self, client: TestClient, session: Session, test_user: User):
        """Test that login creates and returns a refresh token."""
        # Login to get tokens
        login_data = {
            "username": "testuser",
            "password": "testpass123"
        }
        response = client.post("/auth/token", data=login_data)
        assert response.status_code == 200
        
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data
        
        # Verify refresh token exists in database
        refresh_token = session.exec(
            select(RefreshToken).where(RefreshToken.token == data["refresh_token"])
        ).first()
        assert refresh_token is not None
        assert refresh_token.user_id == test_user.id
        assert not refresh_token.is_revoked
        assert refresh_token.jti is not None
        
    def test_refresh_token_creates_new_access_token(self, client: TestClient, session: Session, test_user: User):
        """Test that refresh token can create a new access token."""
        # Login to get tokens
        login_data = {
            "username": "testuser", 
            "password": "testpass123"
        }
        login_response = client.post("/auth/token", data=login_data)
        tokens = login_response.json()
        
        # Wait a moment to ensure different timestamps
        import time
        time.sleep(1)
        
        # Use refresh token to get new access token
        refresh_request = {
            "refresh_token": tokens["refresh_token"]
        }
        refresh_response = client.post("/auth/refresh", json=refresh_request)
        assert refresh_response.status_code == 200
        
        new_tokens = refresh_response.json()
        assert "access_token" in new_tokens
        assert new_tokens["token_type"] == "bearer"
        assert "expires_in" in new_tokens
        
        # New access token should be different from original (due to different issued at time)
        assert new_tokens["access_token"] != tokens["access_token"]
        
    def test_refresh_with_invalid_token_fails(self, client: TestClient):
        """Test that invalid refresh token returns 401."""
        refresh_request = {
            "refresh_token": "invalid-token-uuid"
        }
        response = client.post("/auth/refresh", json=refresh_request)
        assert response.status_code == 401
        assert "Invalid or expired refresh token" in response.json()["detail"]
        
    def test_refresh_with_revoked_token_fails(self, client: TestClient, session: Session, test_user: User, auth_manager: DatabaseAuthManager):
        """Test that revoked refresh token returns 401."""
        # Create and revoke a refresh token
        refresh_token = auth_manager.create_refresh_token(session, test_user.id)
        refresh_token.is_revoked = True
        session.commit()
        
        refresh_request = {
            "refresh_token": refresh_token.token
        }
        response = client.post("/auth/refresh", json=refresh_request)
        assert response.status_code == 401
        assert "Invalid or expired refresh token" in response.json()["detail"]
        
    def test_refresh_with_expired_token_fails(self, client: TestClient, session: Session, test_user: User, auth_manager: DatabaseAuthManager):
        """Test that expired refresh token returns 401."""
        # Create an expired refresh token
        refresh_token = RefreshToken(
            user_id=test_user.id,
            expires_at=datetime.utcnow() - timedelta(days=1)  # Expired
        )
        session.add(refresh_token)
        session.commit()
        session.refresh(refresh_token)
        
        refresh_request = {
            "refresh_token": refresh_token.token
        }
        response = client.post("/auth/refresh", json=refresh_request)
        assert response.status_code == 401
        assert "Invalid or expired refresh token" in response.json()["detail"]


class TestRefreshTokenRevocation:
    """Test refresh token revocation functionality."""
    
    def test_revoke_specific_token(self, client: TestClient, session: Session, test_user: User):
        """Test revoking a specific refresh token."""
        # Login to get tokens
        login_data = {
            "username": "testuser",
            "password": "testpass123"
        }
        login_response = client.post("/auth/token", data=login_data)
        tokens = login_response.json()
        
        # Revoke the specific refresh token
        revoke_request = {
            "refresh_token": tokens["refresh_token"]
        }
        headers = {"Authorization": f"Bearer {tokens['access_token']}"}
        response = client.post("/auth/revoke", json=revoke_request, headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert data["message"] == "Refresh token revoked successfully"
        assert data["revoked_count"] == 1
        
        # Verify token is revoked in database
        refresh_token = session.exec(
            select(RefreshToken).where(RefreshToken.token == tokens["refresh_token"])
        ).first()
        assert refresh_token.is_revoked
        
        # Try to use revoked token
        refresh_request = {
            "refresh_token": tokens["refresh_token"]
        }
        refresh_response = client.post("/auth/refresh", json=refresh_request)
        assert refresh_response.status_code == 401
        
    def test_revoke_all_user_tokens(self, client: TestClient, session: Session, test_user: User, auth_manager: DatabaseAuthManager):
        """Test revoking all refresh tokens for a user."""
        # Login to get access token for authentication (this creates 1 refresh token)
        login_data = {
            "username": "testuser",
            "password": "testpass123"
        }
        login_response = client.post("/auth/token", data=login_data)
        access_token = login_response.json()["access_token"]
        
        # Create additional refresh tokens (revoke_existing=False to keep login token)
        token1 = auth_manager.create_refresh_token(session, test_user.id, revoke_existing=False)
        token2 = auth_manager.create_refresh_token(session, test_user.id, revoke_existing=False)
        
        # Verify we have 3 tokens total (login + 2 additional)
        user_tokens_before = session.exec(
            select(RefreshToken).where(
                (RefreshToken.user_id == test_user.id) &
                (RefreshToken.is_revoked == False)
            )
        ).all()
        assert len(user_tokens_before) == 3
        
        # Revoke all tokens (don't specify refresh_token)
        revoke_request = {}
        headers = {"Authorization": f"Bearer {access_token}"}
        response = client.post("/auth/revoke", json=revoke_request, headers=headers)
        assert response.status_code == 200
        
        data = response.json()
        assert "All refresh tokens revoked successfully" in data["message"]
        assert data["revoked_count"] == 3  # All 3 tokens
        
        # Verify tokens are revoked in database
        user_tokens = session.exec(
            select(RefreshToken).where(
                (RefreshToken.user_id == test_user.id) &
                (RefreshToken.is_revoked == False)
            )
        ).all()
        assert len(user_tokens) == 0
        
    def test_revoke_nonexistent_token(self, client: TestClient, test_user: User):
        """Test revoking a non-existent refresh token returns 404."""
        # Login to get access token
        login_data = {
            "username": "testuser",
            "password": "testpass123"
        }
        login_response = client.post("/auth/token", data=login_data)
        access_token = login_response.json()["access_token"]
        
        revoke_request = {
            "refresh_token": "nonexistent-token"
        }
        headers = {"Authorization": f"Bearer {access_token}"}
        response = client.post("/auth/revoke", json=revoke_request, headers=headers)
        assert response.status_code == 404
        assert "Refresh token not found" in response.json()["detail"]
        
    def test_revoke_requires_authentication(self, client: TestClient):
        """Test that revoke endpoint requires authentication."""
        revoke_request = {
            "refresh_token": "some-token"
        }
        response = client.post("/auth/revoke", json=revoke_request)
        assert response.status_code == 401


class TestRefreshTokenDatabase:
    """Test refresh token database operations."""
    
    def test_refresh_token_has_unique_jti(self, session: Session, test_user: User, auth_manager: DatabaseAuthManager):
        """Test that each refresh token has a unique JTI."""
        token1 = auth_manager.create_refresh_token(session, test_user.id, revoke_existing=False)
        token2 = auth_manager.create_refresh_token(session, test_user.id, revoke_existing=False)
        
        assert token1.jti != token2.jti
        assert token1.jti is not None
        assert token2.jti is not None
        
    def test_verify_refresh_token_by_jti(self, session: Session, test_user: User, auth_manager: DatabaseAuthManager):
        """Test verifying refresh token by JTI."""
        refresh_token = auth_manager.create_refresh_token(session, test_user.id)
        
        # Verify by JTI
        verified = auth_manager.verify_refresh_token_by_jti(session, refresh_token.jti)
        assert verified is not None
        assert verified.id == refresh_token.id
        
        # Verify non-existent JTI returns None
        verified_none = auth_manager.verify_refresh_token_by_jti(session, "nonexistent-jti")
        assert verified_none is None
        
    def test_login_revokes_existing_tokens(self, session: Session, test_user: User, auth_manager: DatabaseAuthManager):
        """Test that login revokes existing refresh tokens by default."""
        # Create initial token
        old_token = auth_manager.create_refresh_token(session, test_user.id)
        assert not old_token.is_revoked
        
        # Login creates new token and revokes old ones
        new_tokens = auth_manager.create_login_tokens(session, test_user)
        
        # Refresh old token from database
        session.refresh(old_token)
        assert old_token.is_revoked
        
        # New token should exist and be valid
        new_refresh_token = session.exec(
            select(RefreshToken).where(RefreshToken.token == new_tokens["refresh_token"])
        ).first()
        assert new_refresh_token is not None
        assert not new_refresh_token.is_revoked


class TestRefreshTokenSecurity:
    """Test refresh token security aspects."""
    
    def test_refresh_token_uses_user_info_for_access_token(self, client: TestClient, session: Session, test_user: User):
        """Test that refresh creates access token with correct user info."""
        # Login to get tokens
        login_data = {
            "username": "testuser",
            "password": "testpass123"
        }
        login_response = client.post("/auth/token", data=login_data)
        tokens = login_response.json()
        
        # Use refresh token
        refresh_request = {
            "refresh_token": tokens["refresh_token"]
        }
        refresh_response = client.post("/auth/refresh", json=refresh_request)
        new_tokens = refresh_response.json()
        
        # Use new access token to access protected endpoint
        headers = {"Authorization": f"Bearer {new_tokens['access_token']}"}
        me_response = client.get("/user/me", headers=headers)
        assert me_response.status_code == 200
        
        user_data = me_response.json()
        assert user_data["username"] == "testuser"
        assert user_data["email"] == "test@example.com"
        
    def test_refresh_token_for_deleted_user_fails(self, client: TestClient, session: Session, test_user: User, auth_manager: DatabaseAuthManager):
        """Test that refresh token fails if user is deleted."""
        # Create refresh token
        refresh_token = auth_manager.create_refresh_token(session, test_user.id)
        
        # Delete user
        session.delete(test_user)
        session.commit()
        
        # Try to refresh
        refresh_request = {
            "refresh_token": refresh_token.token
        }
        response = client.post("/auth/refresh", json=refresh_request)
        assert response.status_code == 401
        assert "User not found" in response.json()["detail"]