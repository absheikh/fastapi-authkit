"""OAuth2 social login system."""

from .providers import OAuthProvider, GoogleProvider, GitHubProvider
from .config import OAuthConfig, GoogleConfig, GitHubConfig
from .models import OAuthUserInfo
from .service import OAuthService

__all__ = [
    "OAuthProvider",
    "GoogleProvider", 
    "GitHubProvider",
    "OAuthConfig",
    "GoogleConfig",
    "GitHubConfig", 
    "OAuthUserInfo",
    "OAuthService",
]