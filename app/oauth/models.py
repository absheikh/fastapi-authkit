"""OAuth user models."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class OAuthUserInfo:
    """OAuth user information from provider."""
    provider: str  # 'google' or 'github' 
    provider_id: str  # unique ID from provider
    email: str
    name: Optional[str] = None
    avatar_url: Optional[str] = None
    
    def __post_init__(self):
        """Validate required fields."""
        if not self.provider:
            raise ValueError("Provider is required")
        if not self.provider_id:
            raise ValueError("Provider ID is required") 
        if not self.email:
            raise ValueError("Email is required")