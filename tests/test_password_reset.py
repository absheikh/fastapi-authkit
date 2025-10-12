"""
Test password reset functionality.

Tests the complete password reset workflow:
- Forgot password request creates reset token
- Reset password with valid token works
- Reset password with invalid token fails
- Email sending functionality
- Token expiration and security
"""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select
from datetime import datetime, timedelta

from app_with_db import app
from app.models.user import User, UserCreate, PasswordResetToken
from app.database import get_session
from app.auth import DatabaseAuthManager, AuthConfig
from app.email import TestEmailSender, EmailMessage


@pytest.fixture
def auth_manager():
    """Create auth manager for testing."""
    config = AuthConfig()
    return DatabaseAuthManager(config)


@pytest.fixture
def test_user(session: Session, auth_manager: DatabaseAuthManager):
    """Create a test user."""
    user_data = UserCreate(
        username="resetuser",
        email="reset@example.com",
        password="oldpass123"
    )
    user = auth_manager.create_user(session, user_data)
    return user


@pytest.fixture
def test_email_sender():
    """Create test email sender."""
    return TestEmailSender()


class TestPasswordResetWorkflow:
    """Test the complete password reset workflow."""
    
    def test_forgot_password_with_valid_email(self, client: TestClient, session: Session, test_user: User):
        """Test forgot password with valid email address."""
        response = client.post("/auth/forgot-password", json={
            "email": "reset@example.com"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "If your email is registered" in data["message"]
        assert "token" in data  # Dev mode includes token
        
        # Verify reset token was created in database
        reset_token = session.exec(
            select(PasswordResetToken).where(PasswordResetToken.user_id == test_user.id)
        ).first()
        assert reset_token is not None
        assert not reset_token.is_used
        assert reset_token.expires_at > datetime.utcnow()
        assert data["token"] == reset_token.token
    
    def test_forgot_password_with_invalid_email(self, client: TestClient):
        """Test forgot password with non-existent email."""
        response = client.post("/auth/forgot-password", json={
            "email": "nonexistent@example.com"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "If your email is registered" in data["message"]
        # Should still return success for security
        
    def test_forgot_password_with_invalid_email_format(self, client: TestClient):
        """Test forgot password with invalid email format."""
        response = client.post("/auth/forgot-password", json={
            "email": "not-an-email"
        })
        
        assert response.status_code == 422  # Validation error
    
    def test_reset_password_with_valid_token(self, client: TestClient, session: Session, test_user: User, auth_manager: DatabaseAuthManager):
        """Test reset password with valid token."""
        # Create reset token
        reset_token = auth_manager.create_reset_token(session, test_user)
        
        # Reset password
        response = client.post("/auth/reset-password", json={
            "token": reset_token.token,
            "new_password": "newpass123"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "Password has been reset successfully" in data["message"]
        
        # Verify token was marked as used
        session.refresh(reset_token)
        assert reset_token.is_used
        
        # Verify user password was changed
        session.refresh(test_user)
        assert test_user.password_hash == auth_manager._hash_password("newpass123")
        assert test_user.updated_at is not None
    
    def test_reset_password_with_invalid_token(self, client: TestClient):
        """Test reset password with invalid token."""
        response = client.post("/auth/reset-password", json={
            "token": "invalid-token",
            "new_password": "newpass123"
        })
        
        assert response.status_code == 400
        assert "Invalid or expired reset token" in response.json()["detail"]
    
    def test_reset_password_with_used_token(self, client: TestClient, session: Session, test_user: User, auth_manager: DatabaseAuthManager):
        """Test reset password with already used token."""
        # Create and use reset token
        reset_token = auth_manager.create_reset_token(session, test_user)
        auth_manager.reset_password(session, reset_token.token, "firstnewpass")
        
        # Try to use token again
        response = client.post("/auth/reset-password", json={
            "token": reset_token.token,
            "new_password": "secondnewpass"
        })
        
        assert response.status_code == 400
        assert "Invalid or expired reset token" in response.json()["detail"]
    
    def test_reset_password_with_expired_token(self, client: TestClient, session: Session, test_user: User):
        """Test reset password with expired token."""
        # Create expired reset token
        expired_token = PasswordResetToken(
            user_id=test_user.id,
            expires_at=datetime.utcnow() - timedelta(hours=1)  # Expired
        )
        session.add(expired_token)
        session.commit()
        session.refresh(expired_token)
        
        response = client.post("/auth/reset-password", json={
            "token": expired_token.token,
            "new_password": "newpass123"
        })
        
        assert response.status_code == 400
        assert "Invalid or expired reset token" in response.json()["detail"]
        
        # Verify token was marked as used (cleanup)
        session.refresh(expired_token)
        assert expired_token.is_used
    
    def test_complete_password_reset_workflow(self, client: TestClient, session: Session, test_user: User):
        """Test complete workflow: forgot -> reset -> login with new password."""
        # Step 1: Request password reset
        forgot_response = client.post("/auth/forgot-password", json={
            "email": "reset@example.com"
        })
        assert forgot_response.status_code == 200
        reset_token = forgot_response.json()["token"]
        
        # Step 2: Reset password
        reset_response = client.post("/auth/reset-password", json={
            "token": reset_token,
            "new_password": "brandnewpass123"
        })
        assert reset_response.status_code == 200
        
        # Step 3: Login with new password
        login_response = client.post("/auth/token", data={
            "username": "resetuser",
            "password": "brandnewpass123"
        })
        assert login_response.status_code == 200
        assert "access_token" in login_response.json()
        
        # Step 4: Verify old password no longer works
        old_login_response = client.post("/auth/token", data={
            "username": "resetuser", 
            "password": "oldpass123"
        })
        assert old_login_response.status_code == 401


class TestPasswordResetSecurity:
    """Test security aspects of password reset."""
    
    def test_reset_password_short_password_validation(self, client: TestClient, session: Session, test_user: User, auth_manager: DatabaseAuthManager):
        """Test password validation on reset."""
        reset_token = auth_manager.create_reset_token(session, test_user)
        
        response = client.post("/auth/reset-password", json={
            "token": reset_token.token,
            "new_password": "short"  # Too short
        })
        
        assert response.status_code == 422  # Validation error
    
    def test_forgot_password_invalidates_existing_tokens(self, client: TestClient, session: Session, test_user: User, auth_manager: DatabaseAuthManager):
        """Test that requesting new reset token invalidates existing ones."""
        # Create first reset token
        first_token = auth_manager.create_reset_token(session, test_user)
        assert not first_token.is_used
        
        # Request another reset (via API)
        response = client.post("/auth/forgot-password", json={
            "email": "reset@example.com"
        })
        assert response.status_code == 200
        second_token_str = response.json()["token"]
        
        # First token should be invalidated
        session.refresh(first_token)
        assert first_token.is_used
        
        # Second token should work
        reset_response = client.post("/auth/reset-password", json={
            "token": second_token_str,
            "new_password": "newpass123"
        })
        assert reset_response.status_code == 200
    
    def test_reset_password_revokes_refresh_tokens(self, client: TestClient, session: Session, test_user: User, auth_manager: DatabaseAuthManager):
        """Test that password reset revokes all user's refresh tokens."""
        # Create refresh token by logging in
        login_response = client.post("/auth/token", data={
            "username": "resetuser",
            "password": "oldpass123"
        })
        refresh_token = login_response.json()["refresh_token"]
        
        # Verify refresh token works
        refresh_response = client.post("/auth/refresh", json={
            "refresh_token": refresh_token
        })
        assert refresh_response.status_code == 200
        
        # Reset password
        reset_token = auth_manager.create_reset_token(session, test_user)
        reset_response = client.post("/auth/reset-password", json={
            "token": reset_token.token,
            "new_password": "newpass123"
        })
        assert reset_response.status_code == 200
        
        # Refresh token should now be invalid
        refresh_response = client.post("/auth/refresh", json={
            "refresh_token": refresh_token
        })
        assert refresh_response.status_code == 401
    
    def test_inactive_user_cannot_reset_password(self, client: TestClient, session: Session, auth_manager: DatabaseAuthManager):
        """Test that inactive users cannot reset passwords."""
        # Create inactive user
        user_data = UserCreate(
            username="inactiveuser",
            email="inactive@example.com", 
            password="password123"
        )
        user = auth_manager.create_user(session, user_data)
        user.is_active = False
        session.commit()
        
        # Request password reset
        response = client.post("/auth/forgot-password", json={
            "email": "inactive@example.com"
        })
        
        # Should return success but no token created
        assert response.status_code == 200
        data = response.json()
        assert "token" not in data or data["token"] is None


class TestEmailSending:
    """Test email sending functionality."""
    
    def test_send_password_reset_email(self, session: Session, test_user: User, auth_manager: DatabaseAuthManager, test_email_sender: TestEmailSender):
        """Test password reset email sending."""
        reset_token = auth_manager.create_reset_token(session, test_user)
        
        # Send email
        import asyncio
        success = asyncio.run(auth_manager.send_password_reset_email(test_email_sender, test_user, reset_token))
        assert success
        
        # Verify email was sent
        assert len(test_email_sender.sent_emails) == 1
        email = test_email_sender.sent_emails[0]
        
        assert email.to == test_user.email
        assert "Password Reset Request" in email.subject
        assert test_user.username in email.body
        assert reset_token.token in email.body
        assert reset_token.token in email.html_body
        assert "expire in 1 hour" in email.body.lower()
    
    def test_multiple_reset_emails_to_same_user(self, session: Session, test_user: User, auth_manager: DatabaseAuthManager, test_email_sender: TestEmailSender):
        """Test multiple password reset emails to same user."""
        # First reset request
        first_token = auth_manager.create_reset_token(session, test_user)
        import asyncio
        asyncio.run(auth_manager.send_password_reset_email(test_email_sender, test_user, first_token))
        
        # Second reset request
        second_token = auth_manager.create_reset_token(session, test_user)
        asyncio.run(auth_manager.send_password_reset_email(test_email_sender, test_user, second_token))
        
        # Should have two emails
        assert len(test_email_sender.sent_emails) == 2
        emails_to_user = test_email_sender.get_emails_to(test_user.email)
        assert len(emails_to_user) == 2
        
        # Each should have different token
        assert first_token.token in emails_to_user[0].body
        assert second_token.token in emails_to_user[1].body
        assert first_token.token != second_token.token


class TestPasswordResetTokenModel:
    """Test PasswordResetToken model functionality."""
    
    def test_token_generation_uniqueness(self, session: Session, test_user: User, auth_manager: DatabaseAuthManager):
        """Test that reset tokens are unique."""
        token1 = auth_manager.create_reset_token(session, test_user, expires_minutes=60)
        
        # Create another user for another token
        user_data = UserCreate(
            username="anotheruser",
            email="another@example.com",
            password="password123"
        )
        another_user = auth_manager.create_user(session, user_data)
        token2 = auth_manager.create_reset_token(session, another_user, expires_minutes=60)
        
        assert token1.token != token2.token
        assert token1.user_id != token2.user_id
    
    def test_token_expiration_custom_time(self, session: Session, test_user: User, auth_manager: DatabaseAuthManager):
        """Test custom token expiration time."""
        # Create token with 2 hour expiration
        reset_token = auth_manager.create_reset_token(session, test_user, expires_minutes=120)
        
        # Check expiration is approximately 2 hours from now
        expected_expiry = datetime.utcnow() + timedelta(minutes=120)
        actual_expiry = reset_token.expires_at
        
        # Allow 10 seconds difference for test execution time
        diff = abs((actual_expiry - expected_expiry).total_seconds())
        assert diff < 10