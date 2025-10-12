"""OAuth provider configuration models."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass
class OAuthConfig(ABC):
    """Base OAuth configuration."""
    client_id: str
    client_secret: str
    redirect_uri: str


@dataclass 
class GoogleConfig(OAuthConfig):
    """Google OAuth configuration."""
    
    @property
    def authorization_url(self) -> str:
        """Google OAuth authorization URL."""
        return "https://accounts.google.com/o/oauth2/auth"
    
    @property
    def token_url(self) -> str:
        """Google OAuth token URL."""
        return "https://oauth2.googleapis.com/token"
    
    @property
    def user_info_url(self) -> str:
        """Google user info URL."""
        return "https://www.googleapis.com/oauth2/v2/userinfo"
    
    @property
    def scopes(self) -> list[str]:
        """Required OAuth scopes."""
        return ["openid", "email", "profile"]


@dataclass
class GitHubConfig(OAuthConfig):
    """GitHub OAuth configuration."""
    
    @property
    def authorization_url(self) -> str:
        """GitHub OAuth authorization URL."""
        return "https://github.com/login/oauth/authorize"
    
    @property
    def token_url(self) -> str:
        """GitHub OAuth token URL."""
        return "https://github.com/login/oauth/access_token"
    
    @property
    def user_info_url(self) -> str:
        """GitHub user info URL."""
        return "https://api.github.com/user"
    
    @property
    def user_email_url(self) -> str:
        """GitHub user email URL."""
        return "https://api.github.com/user/emails"
    
    @property
    def scopes(self) -> list[str]:
        """Required OAuth scopes.""" 
        return ["user:email"]