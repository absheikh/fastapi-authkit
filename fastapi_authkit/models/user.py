"""User model for FastAPI AuthKit."""

from datetime import datetime
from typing import Optional

from sqlmodel import Field, SQLModel


class UserBase(SQLModel):
    """Base user model with common fields."""
    email: str = Field(unique=True, index=True)
    username: Optional[str] = Field(default=None, unique=True, index=True)
    first_name: Optional[str] = Field(default=None)
    last_name: Optional[str] = Field(default=None)
    is_active: bool = Field(default=True)
    is_superuser: bool = Field(default=False)
    is_verified: bool = Field(default=False)


class User(UserBase, table=True):
    """User model for database storage."""
    id: Optional[int] = Field(default=None, primary_key=True)
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: Optional[datetime] = Field(default=None)
    
    # Two-factor authentication
    totp_secret: Optional[str] = Field(default=None)
    backup_codes: Optional[str] = Field(default=None)  # JSON string
    
    # Social authentication
    google_id: Optional[str] = Field(default=None)
    github_id: Optional[str] = Field(default=None)


class UserCreate(UserBase):
    """Schema for creating a new user."""
    password: str = Field(min_length=8)


class UserRead(UserBase):
    """Schema for reading user data (public)."""
    id: int
    created_at: datetime
    last_login: Optional[datetime]


class UserUpdate(SQLModel):
    """Schema for updating user data."""
    email: Optional[str] = None
    username: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    is_active: Optional[bool] = None
    is_verified: Optional[bool] = None