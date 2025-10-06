"""Refresh token model for FastAPI AuthKit."""

from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class RefreshToken(SQLModel, table=True):
    """Refresh token model for database storage."""
    id: Optional[int] = Field(default=None, primary_key=True)
    token: str = Field(unique=True, index=True)
    user_id: int = Field(foreign_key="user.id")
    expires_at: datetime
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_revoked: bool = Field(default=False)
    
    # Optional: Track device/client information
    client_info: Optional[str] = Field(default=None)
    ip_address: Optional[str] = Field(default=None)