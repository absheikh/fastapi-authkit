"""
Comprehensive tests for OAuth2 social login functionality.

Tests OAuth providers, service layer, and API endpoints using mocked responses
to avoid making actual external API calls.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from sqlmodel import Session, create_engine, SQLModel
from sqlmodel.pool import StaticPool

from app.oauth import OAuthService, GoogleProvider, GitHubProvider, GoogleConfig, GitHubConfig
from app.oauth.models import OAuthUserInfo
from app.auth.manager import DatabaseAuthManager, AuthConfig
from app.models.user import User, UserRole, OAuthAccount
from app_with_db import app


# Test database setup
@pytest.fixture
def test_session():
    """Create a test database session."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    
    with Session(engine) as session:
        yield session


@pytest.fixture
def auth_manager():
    """Create a test auth manager."""
    config = AuthConfig()
    return DatabaseAuthManager(config)


@pytest.fixture
def oauth_service(auth_manager):
    """Create a test OAuth service."""
    service = OAuthService(auth_manager)
    
    # Configure test providers
    service.configure_google(
        client_id="test-google-client-id",
        client_secret="test-google-secret", 
        redirect_uri="http://localhost:8000/auth/oauth/google/callback"
    )
    
    service.configure_github(
        client_id="test-github-client-id",
        client_secret="test-github-secret",
        redirect_uri="http://localhost:8000/auth/oauth/github/callback"
    )
    
    return service


@pytest.fixture
def test_client():
    """Create a test client for API testing."""
    return TestClient(app)


class TestOAuthProviders:
    """Test OAuth provider implementations."""
    
    def test_google_provider_authorization_url(self):
        """Test Google authorization URL generation."""
        config = GoogleConfig(
            client_id="test-client-id",
            client_secret="test-secret",
            redirect_uri="http://localhost/callback"
        )
        provider = GoogleProvider(config)
        
        url = provider.get_authorization_url(state="test-state")
        
        assert "accounts.google.com/o/oauth2/auth" in url
        assert "client_id=test-client-id" in url
        assert "state=test-state" in url
        assert "scope=openid+email+profile" in url
    
    def test_github_provider_authorization_url(self):
        """Test GitHub authorization URL generation."""
        config = GitHubConfig(
            client_id="test-client-id",
            client_secret="test-secret",
            redirect_uri="http://localhost/callback"
        )
        provider = GitHubProvider(config)
        
        url = provider.get_authorization_url(state="test-state")
        
        assert "github.com/login/oauth/authorize" in url
        assert "client_id=test-client-id" in url
        assert "state=test-state" in url
        assert "scope=user%3Aemail" in url
    
    @pytest.mark.asyncio
    async def test_google_token_exchange(self):
        """Test Google token exchange with mocked response."""
        config = GoogleConfig(
            client_id="test-client-id",
            client_secret="test-secret",
            redirect_uri="http://localhost/callback"
        )
        provider = GoogleProvider(config)
        
        mock_response = MagicMock()
        mock_response.json.return_value = {"access_token": "test-access-token"}
        mock_response.raise_for_status.return_value = None
        
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.post.return_value = mock_response
            
            token = await provider.exchange_code_for_token("test-code", "test-state")
            assert token == "test-access-token"
    
    @pytest.mark.asyncio
    async def test_google_get_user_info(self):
        """Test Google user info retrieval with mocked response."""
        config = GoogleConfig(
            client_id="test-client-id", 
            client_secret="test-secret",
            redirect_uri="http://localhost/callback"
        )
        provider = GoogleProvider(config)
        
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "id": "123456789",
            "email": "test@google.com",
            "name": "Test User",
            "picture": "https://example.com/avatar.jpg"
        }
        mock_response.raise_for_status.return_value = None
        
        with patch("httpx.AsyncClient") as mock_client:
            mock_client.return_value.__aenter__.return_value.get.return_value = mock_response
            
            user_info = await provider.get_user_info("test-access-token")
            
            assert user_info.provider == "google"
            assert user_info.provider_id == "123456789"
            assert user_info.email == "test@google.com"
            assert user_info.name == "Test User"
            assert user_info.avatar_url == "https://example.com/avatar.jpg"
    
    @pytest.mark.asyncio
    async def test_github_get_user_info(self):
        """Test GitHub user info retrieval with mocked responses."""
        config = GitHubConfig(
            client_id="test-client-id",
            client_secret="test-secret", 
            redirect_uri="http://localhost/callback"
        )
        provider = GitHubProvider(config)
        
        # Mock user profile response
        mock_user_response = MagicMock()
        mock_user_response.json.return_value = {
            "id": 987654321,
            "email": None,  # GitHub may not include email in profile
            "name": "GitHub User",
            "avatar_url": "https://github.com/avatar.jpg"
        }
        mock_user_response.raise_for_status.return_value = None
        
        # Mock email response
        mock_email_response = MagicMock()
        mock_email_response.json.return_value = [
            {"email": "test@github.com", "primary": True, "verified": True}
        ]
        mock_email_response.raise_for_status.return_value = None
        
        with patch("httpx.AsyncClient") as mock_client:
            mock_async_client = mock_client.return_value.__aenter__.return_value
            mock_async_client.get.side_effect = [mock_user_response, mock_email_response]
            
            user_info = await provider.get_user_info("test-access-token")
            
            assert user_info.provider == "github"
            assert user_info.provider_id == "987654321"
            assert user_info.email == "test@github.com"
            assert user_info.name == "GitHub User"
            assert user_info.avatar_url == "https://github.com/avatar.jpg"


class TestOAuthService:
    """Test OAuth service layer."""
    
    def test_provider_registration(self, oauth_service):
        """Test provider registration and retrieval."""
        assert oauth_service.get_provider("google") is not None
        assert oauth_service.get_provider("github") is not None
        assert oauth_service.get_provider("nonexistent") is None
        
        providers = oauth_service.get_available_providers()
        assert "google" in providers
        assert "github" in providers
    
    def test_authorization_url_generation(self, oauth_service):
        """Test authorization URL generation through service."""
        url = oauth_service.generate_authorization_url("google")
        assert "accounts.google.com/o/oauth2/auth" in url
        
        # Test with redirect parameter
        url_with_redirect = oauth_service.generate_authorization_url("google", "https://example.com")
        assert "accounts.google.com/o/oauth2/auth" in url_with_redirect
    
    def test_authorization_url_invalid_provider(self, oauth_service):
        """Test authorization URL generation with invalid provider."""
        with pytest.raises(ValueError, match="not configured"):
            oauth_service.generate_authorization_url("invalid")
    
    @pytest.mark.asyncio
    async def test_oauth_callback_new_user(self, oauth_service, test_session, auth_manager):
        """Test OAuth callback flow creating new user."""
        # Mock provider responses
        mock_provider = AsyncMock()
        mock_provider.exchange_code_for_token.return_value = "test-access-token"
        mock_provider.get_user_info.return_value = OAuthUserInfo(
            provider="google",
            provider_id="123456789",
            email="newuser@google.com",
            name="New User",
            avatar_url="https://example.com/avatar.jpg"
        )
        
        oauth_service.providers["google"] = mock_provider
        
        # Set up valid state in the OAuth service
        oauth_service._state_store["test-state"] = {
            "provider": "google",
            "redirect_after_login": None
        }
        
        # Mock auth manager methods
        with patch.object(auth_manager, 'find_or_create_oauth_user') as mock_find_create, \
             patch.object(auth_manager, 'create_access_token') as mock_create_access, \
             patch.object(auth_manager, 'create_refresh_token') as mock_create_refresh:
            
            # Setup return values
            mock_user = User(
                id=1,
                email="newuser@google.com", 
                username="newuser",
                password_hash="oauth",
                role=UserRole.USER
            )
            mock_oauth_account = OAuthAccount(
                id=1,
                user_id=1,
                provider="google",
                provider_id="123456789",
                email="newuser@google.com"
            )
            
            mock_find_create.return_value = (mock_user, True, mock_oauth_account)
            mock_create_access.return_value = {"access_token": "jwt-token", "expires_in": 1800}
            mock_refresh_token = MagicMock()
            mock_refresh_token.jti = "refresh-token-jti"
            mock_create_refresh.return_value = mock_refresh_token
            
            # Test callback
            result = await oauth_service.handle_oauth_callback(
                test_session, "google", "auth-code", "test-state"
            )
            
            assert result.access_token == "jwt-token"
            assert result.refresh_token == "refresh-token-jti"
            assert result.user.email == "newuser@google.com"
            assert result.is_new_user is True


class TestOAuthAPI:
    """Test OAuth API endpoints."""
    
    def test_get_oauth_providers(self, test_client):
        """Test GET /auth/oauth/providers endpoint."""
        response = test_client.get("/auth/oauth/providers")
        assert response.status_code == 200
        
        data = response.json()
        assert "providers" in data
        assert "available" in data
        assert "message" in data
    
    def test_oauth_login_endpoint(self, test_client):
        """Test GET /auth/oauth/{provider}/login endpoint."""
        # This will fail with placeholder credentials, but we can test the structure
        response = test_client.get("/auth/oauth/google/login")
        assert response.status_code in [200, 400]  # 400 if not configured, 200 if configured
        
        if response.status_code == 200:
            data = response.json()
            assert "authorization_url" in data
            assert "provider" in data
    
    @patch('app_with_db.oauth_service')
    def test_oauth_callback_success(self, mock_oauth_service, test_client):
        """Test successful OAuth callback."""
        # Mock successful OAuth response
        mock_response = MagicMock()
        mock_response.access_token = "test-jwt-token"
        mock_response.refresh_token = "test-refresh-token"
        mock_response.token_type = "bearer"
        mock_response.expires_in = 1800
        mock_response.user = MagicMock()
        mock_response.user.id = 1
        mock_response.user.email = "test@example.com"
        mock_response.user.username = "testuser"
        mock_response.user.is_active = True
        mock_response.user.role = UserRole.USER
        mock_response.user.created_at = "2024-01-01T00:00:00"
        mock_response.is_new_user = True
        
        mock_oauth_service.handle_oauth_callback = AsyncMock(return_value=mock_response)
        
        response = test_client.post(
            "/auth/oauth/google/callback",
            json={"code": "auth-code", "state": "test-state"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["access_token"] == "test-jwt-token"
        assert data["is_new_user"] is True
    
    @patch('app_with_db.oauth_service')
    def test_oauth_callback_error(self, mock_oauth_service, test_client):
        """Test OAuth callback with error."""
        mock_oauth_service.handle_oauth_callback = AsyncMock(
            side_effect=ValueError("Invalid authorization code")
        )
        
        response = test_client.post(
            "/auth/oauth/google/callback",
            json={"code": "invalid-code", "state": "test-state"}
        )
        
        assert response.status_code == 400
        assert "Google OAuth error" in response.json()["detail"]


class TestOAuthUserInfo:
    """Test OAuth user info model validation."""
    
    def test_valid_oauth_user_info(self):
        """Test creating valid OAuth user info."""
        info = OAuthUserInfo(
            provider="google",
            provider_id="123456789",
            email="test@example.com",
            name="Test User",
            avatar_url="https://example.com/avatar.jpg"
        )
        
        assert info.provider == "google"
        assert info.provider_id == "123456789"
        assert info.email == "test@example.com"
    
    def test_oauth_user_info_validation(self):
        """Test OAuth user info validation."""
        with pytest.raises(ValueError, match="Provider is required"):
            OAuthUserInfo(provider="", provider_id="123", email="test@example.com")
        
        with pytest.raises(ValueError, match="Provider ID is required"):
            OAuthUserInfo(provider="google", provider_id="", email="test@example.com")
        
        with pytest.raises(ValueError, match="Email is required"):
            OAuthUserInfo(provider="google", provider_id="123", email="")


class TestOAuthDatabaseOperations:
    """Test OAuth database operations."""
    
    def test_create_oauth_account(self, test_session, auth_manager):
        """Test creating OAuth account in database."""
        # First create a user
        user = User(
            email="test@example.com",
            username="testuser",
            password_hash="hashed",
            role=UserRole.USER
        )
        test_session.add(user)
        test_session.commit()
        test_session.refresh(user)
        
        # Create OAuth info
        oauth_info = OAuthUserInfo(
            provider="google",
            provider_id="123456789",
            email="test@example.com",
            name="Test User"
        )
        
        # Create OAuth account
        oauth_account = auth_manager.create_oauth_account(test_session, user, oauth_info)
        
        assert oauth_account.user_id == user.id
        assert oauth_account.provider == "google"
        assert oauth_account.provider_id == "123456789"
    
    def test_find_oauth_account(self, test_session, auth_manager):
        """Test finding existing OAuth account."""
        # Create user and OAuth account
        user = User(
            email="test@example.com",
            username="testuser", 
            password_hash="hashed",
            role=UserRole.USER
        )
        test_session.add(user)
        test_session.commit()
        test_session.refresh(user)
        
        oauth_account = OAuthAccount(
            user_id=user.id,
            provider="google",
            provider_id="123456789",
            email="test@example.com"
        )
        test_session.add(oauth_account)
        test_session.commit()
        
        # Find OAuth account
        found_account = auth_manager.get_oauth_account(test_session, "google", "123456789")
        assert found_account is not None
        assert found_account.provider == "google"
        assert found_account.provider_id == "123456789"
    
    def test_create_user_from_oauth(self, test_session, auth_manager):
        """Test creating user from OAuth information."""
        oauth_info = OAuthUserInfo(
            provider="google",
            provider_id="123456789",
            email="oauth@example.com",
            name="OAuth User"
        )
        
        user = auth_manager.create_user_from_oauth(test_session, oauth_info)
        
        assert user.email == "oauth@example.com"
        assert user.username == "oauth"  # Derived from email
        assert user.password_hash == "oauth"  # OAuth placeholder
        assert user.role == UserRole.USER
    
    def test_find_or_create_oauth_user_new_user(self, test_session, auth_manager):
        """Test finding or creating OAuth user - new user case."""
        oauth_info = OAuthUserInfo(
            provider="github",
            provider_id="987654321",
            email="newgithub@example.com",
            name="GitHub User"
        )
        
        user, is_new_user, oauth_account = auth_manager.find_or_create_oauth_user(
            test_session, oauth_info
        )
        
        assert is_new_user is True
        assert user.email == "newgithub@example.com"
        assert oauth_account.provider == "github"
        assert oauth_account.provider_id == "987654321"
    
    def test_find_or_create_oauth_user_existing_user(self, test_session, auth_manager):
        """Test finding or creating OAuth user - existing user case."""
        # Create existing user
        existing_user = User(
            email="existing@example.com",
            username="existing",
            password_hash="hashed",
            role=UserRole.USER
        )
        test_session.add(existing_user)
        test_session.commit()
        test_session.refresh(existing_user)
        
        oauth_info = OAuthUserInfo(
            provider="google",
            provider_id="555555555",
            email="existing@example.com",  # Same email as existing user
            name="Existing User"
        )
        
        user, is_new_user, oauth_account = auth_manager.find_or_create_oauth_user(
            test_session, oauth_info
        )
        
        assert is_new_user is False
        assert user.id == existing_user.id
        assert user.email == "existing@example.com"
        assert oauth_account.provider == "google"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])