"""OAuth provider adapters."""

import secrets
from abc import ABC, abstractmethod
from typing import Optional
from urllib.parse import urlencode
import httpx

from .config import OAuthConfig, GoogleConfig, GitHubConfig
from .models import OAuthUserInfo


class OAuthProvider(ABC):
    """Base OAuth provider interface."""
    
    def __init__(self, config: OAuthConfig):
        self.config = config
    
    @abstractmethod 
    def get_authorization_url(self, state: Optional[str] = None) -> str:
        """Generate authorization URL with optional state parameter."""
        pass
    
    @abstractmethod
    async def exchange_code_for_token(self, code: str, state: Optional[str] = None) -> str:
        """Exchange authorization code for access token."""
        pass
    
    @abstractmethod
    async def get_user_info(self, access_token: str) -> OAuthUserInfo:
        """Get user information using access token."""
        pass


class GoogleProvider(OAuthProvider):
    """Google OAuth provider implementation."""
    
    def __init__(self, config: GoogleConfig):
        super().__init__(config)
        self.config: GoogleConfig = config
    
    def get_authorization_url(self, state: Optional[str] = None) -> str:
        """Generate Google OAuth authorization URL."""
        params = {
            "client_id": self.config.client_id,
            "redirect_uri": self.config.redirect_uri,
            "scope": " ".join(self.config.scopes),
            "response_type": "code",
            "access_type": "offline",
            "prompt": "consent"
        }
        if state:
            params["state"] = state
        
        return f"{self.config.authorization_url}?{urlencode(params)}"
    
    async def exchange_code_for_token(self, code: str, state: Optional[str] = None) -> str:
        """Exchange authorization code for Google access token."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.config.token_url,
                data={
                    "client_id": self.config.client_id,
                    "client_secret": self.config.client_secret,
                    "code": code,
                    "grant_type": "authorization_code",
                    "redirect_uri": self.config.redirect_uri,
                },
                headers={"Accept": "application/json"}
            )
            response.raise_for_status()
            token_data = response.json()
            return token_data["access_token"]
    
    async def get_user_info(self, access_token: str) -> OAuthUserInfo:
        """Get Google user information."""
        async with httpx.AsyncClient() as client:
            response = await client.get(
                self.config.user_info_url,
                headers={"Authorization": f"Bearer {access_token}"}
            )
            response.raise_for_status()
            user_data = response.json()
            
            return OAuthUserInfo(
                provider="google",
                provider_id=user_data["id"],
                email=user_data["email"],
                name=user_data.get("name"),
                avatar_url=user_data.get("picture")
            )


class GitHubProvider(OAuthProvider):
    """GitHub OAuth provider implementation."""
    
    def __init__(self, config: GitHubConfig):
        super().__init__(config)
        self.config: GitHubConfig = config
    
    def get_authorization_url(self, state: Optional[str] = None) -> str:
        """Generate GitHub OAuth authorization URL."""
        params = {
            "client_id": self.config.client_id,
            "redirect_uri": self.config.redirect_uri,
            "scope": " ".join(self.config.scopes),
            "response_type": "code",
        }
        if state:
            params["state"] = state
            
        return f"{self.config.authorization_url}?{urlencode(params)}"
    
    async def exchange_code_for_token(self, code: str, state: Optional[str] = None) -> str:
        """Exchange authorization code for GitHub access token."""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                self.config.token_url,
                data={
                    "client_id": self.config.client_id,
                    "client_secret": self.config.client_secret,
                    "code": code,
                },
                headers={"Accept": "application/json"}
            )
            response.raise_for_status()
            token_data = response.json()
            return token_data["access_token"]
    
    async def get_user_info(self, access_token: str) -> OAuthUserInfo:
        """Get GitHub user information."""
        async with httpx.AsyncClient() as client:
            # Get user profile
            user_response = await client.get(
                self.config.user_info_url,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/vnd.github.v3+json"
                }
            )
            user_response.raise_for_status()
            user_data = user_response.json()
            
            # Get user emails (GitHub may not return email in profile)
            email = user_data.get("email")
            if not email:
                email_response = await client.get(
                    self.config.user_email_url,
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Accept": "application/vnd.github.v3+json"
                    }
                )
                email_response.raise_for_status()
                emails = email_response.json()
                
                # Find primary email
                for email_info in emails:
                    if email_info.get("primary", False):
                        email = email_info["email"]
                        break
                
                # Fallback to first email if no primary
                if not email and emails:
                    email = emails[0]["email"]
            
            if not email:
                raise ValueError("Could not retrieve email from GitHub")
            
            return OAuthUserInfo(
                provider="github",
                provider_id=str(user_data["id"]),
                email=email,
                name=user_data.get("name"),
                avatar_url=user_data.get("avatar_url")
            )