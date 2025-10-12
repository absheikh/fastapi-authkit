"""OAuth service layer for handling social login flows."""

import secrets
from typing import Optional, Dict, Any
from sqlmodel import Session

from .providers import OAuthProvider, GoogleProvider, GitHubProvider
from .config import GoogleConfig, GitHubConfig, OAuthConfig
from ..auth.manager import DatabaseAuthManager
from ..models.user import User, OAuthLoginResponse, UserResponse


class OAuthService:
    """
    OAuth service layer for handling social login flows.
    
    Coordinates between OAuth providers and the auth manager to handle
    the complete OAuth authentication flow.
    """
    
    def __init__(self, auth_manager: DatabaseAuthManager):
        self.auth_manager = auth_manager
        self.providers: Dict[str, OAuthProvider] = {}
        self._state_store: Dict[str, Dict[str, Any]] = {}  # Simple in-memory state store
    
    def register_provider(self, name: str, provider: OAuthProvider):
        """Register an OAuth provider."""
        self.providers[name] = provider
    
    def get_provider(self, name: str) -> Optional[OAuthProvider]:
        """Get a registered OAuth provider."""
        return self.providers.get(name)
    
    def configure_google(self, client_id: str, client_secret: str, redirect_uri: str):
        """Configure Google OAuth provider."""
        config = GoogleConfig(
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=redirect_uri
        )
        provider = GoogleProvider(config)
        self.register_provider("google", provider)
    
    def configure_github(self, client_id: str, client_secret: str, redirect_uri: str):
        """Configure GitHub OAuth provider."""
        config = GitHubConfig(
            client_id=client_id,
            client_secret=client_secret,
            redirect_uri=redirect_uri
        )
        provider = GitHubProvider(config)
        self.register_provider("github", provider)
    
    def generate_authorization_url(self, provider_name: str, redirect_after_login: Optional[str] = None) -> str:
        """
        Generate authorization URL for a provider.
        
        Args:
            provider_name: Name of the OAuth provider ('google', 'github')
            redirect_after_login: Optional URL to redirect to after successful login
        
        Returns:
            Authorization URL for the provider
        
        Raises:
            ValueError: If provider is not configured
        """
        provider = self.get_provider(provider_name)
        if not provider:
            raise ValueError(f"OAuth provider '{provider_name}' is not configured")
        
        # Generate state parameter for security
        state = secrets.token_urlsafe(32)
        
        # Store state and any additional data
        self._state_store[state] = {
            "provider": provider_name,
            "redirect_after_login": redirect_after_login,
        }
        
        return provider.get_authorization_url(state)
    
    async def handle_oauth_callback(
        self, 
        session: Session, 
        provider_name: str, 
        code: str, 
        state: Optional[str] = None
    ) -> OAuthLoginResponse:
        """
        Handle OAuth callback and complete the login flow.
        
        Args:
            session: Database session
            provider_name: Name of the OAuth provider
            code: Authorization code from provider
            state: State parameter for security validation
        
        Returns:
            OAuthLoginResponse with tokens and user info
        
        Raises:
            ValueError: If provider not configured or invalid state
        """
        provider = self.get_provider(provider_name)
        if not provider:
            raise ValueError(f"OAuth provider '{provider_name}' is not configured")
        
        # Validate state parameter
        if state:
            stored_state = self._state_store.get(state)
            if not stored_state or stored_state["provider"] != provider_name:
                raise ValueError("Invalid or expired state parameter")
            
            # Clean up state after use
            del self._state_store[state]
        
        # Exchange code for access token
        access_token = await provider.exchange_code_for_token(code, state)
        
        # Get user info from provider
        oauth_user_info = await provider.get_user_info(access_token)
        
        # Find or create user in our system
        user, is_new_user, oauth_account = self.auth_manager.find_or_create_oauth_user(
            session, oauth_user_info
        )
        
        # Generate our own access and refresh tokens
        access_token_data = self.auth_manager.create_access_token(
            data={"sub": str(user.id), "username": user.username, "role": user.role}
        )
        
        refresh_token = self.auth_manager.create_refresh_token(session, user)
        
        # Create response
        user_response = UserResponse(
            id=user.id,
            email=user.email,
            username=user.username,
            is_active=user.is_active,
            role=user.role,
            created_at=user.created_at
        )
        
        return OAuthLoginResponse(
            access_token=access_token_data["access_token"],
            refresh_token=refresh_token.jti,
            token_type="bearer",
            expires_in=access_token_data["expires_in"],
            user=user_response,
            is_new_user=is_new_user
        )
    
    def cleanup_expired_states(self):
        """Clean up expired state tokens (should be called periodically)."""
        # In a production system, you'd want to store states with expiration times
        # and clean them up based on timestamp. For now, this is a placeholder.
        pass
    
    def get_available_providers(self) -> list[str]:
        """Get list of configured OAuth provider names."""
        return list(self.providers.keys())