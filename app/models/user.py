"""
SQLModel User models for authentication and user management.

This module provides:
- User: SQLModel table for storing user data
- UserCreate: Pydantic model for user registration input
- UserResponse: Pydantic model for API responses
- RefreshToken: SQLModel table for refresh token storage
- PasswordResetToken: SQLModel table for password reset tokens
- OAuthAccount: SQLModel table for OAuth provider account links
"""

import uuid
from datetime import datetime
from typing import Optional
from enum import Enum

from sqlmodel import SQLModel, Field
from pydantic import EmailStr, validator


class UserRole(str, Enum):
    """User role enumeration"""
    USER = "user"
    ADMIN = "admin"
    MODERATOR = "moderator"


class User(SQLModel, table=True):
    """
    SQLModel User table for database persistence.
    
    Includes all necessary fields for authentication and user management.
    """
    __tablename__ = "users"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True, max_length=255)
    username: str = Field(unique=True, index=True, max_length=100)
    password_hash: str = Field(max_length=255)
    is_active: bool = Field(default=True)
    role: UserRole = Field(default=UserRole.USER)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default=None)

    class Config:
        arbitrary_types_allowed = True


class UserCreate(SQLModel):
    """
    Pydantic model for user registration input.
    
    Used for POST /auth/register endpoint.
    """
    email: EmailStr
    username: str = Field(min_length=3, max_length=100)
    password: str = Field(min_length=6, max_length=100)
    role: Optional[UserRole] = Field(default=UserRole.USER)

    @validator('username')
    def validate_username(cls, v):
        """Validate username format"""
        if not v.isalnum() and '_' not in v and '-' not in v:
            raise ValueError('Username must contain only alphanumeric characters, underscores, or hyphens')
        return v.lower()

    @validator('password')
    def validate_password(cls, v):
        """Basic password validation"""
        if len(v) < 6:
            raise ValueError('Password must be at least 6 characters long')
        return v


class UserResponse(SQLModel):
    """
    Pydantic model for user API responses.
    
    Excludes sensitive information like password_hash.
    """
    id: int
    email: str
    username: str
    is_active: bool
    role: UserRole
    created_at: datetime
    updated_at: Optional[datetime] = None


class RefreshToken(SQLModel, table=True):
    """
    SQLModel RefreshToken table for managing refresh tokens.
    
    Stores refresh tokens with expiration and user association.
    Includes JWT ID (jti) for proper token identification and revocation.
    """
    __tablename__ = "refresh_tokens"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    jti: str = Field(unique=True, index=True, default_factory=lambda: str(uuid.uuid4()))
    token: str = Field(unique=True, index=True, default_factory=lambda: str(uuid.uuid4()))
    user_id: int = Field(foreign_key="users.id")
    expires_at: datetime
    is_revoked: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        arbitrary_types_allowed = True


class TokenResponse(SQLModel):
    """
    Response model for authentication endpoints.
    
    Includes both access and refresh tokens.
    """
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # Access token expiration in seconds


class UserLogin(SQLModel):
    """
    Model for user login input.
    
    Alternative to OAuth2PasswordRequestForm for JSON-based login.
    """
    username: str  # Can be username or email
    password: str


class RefreshTokenRequest(SQLModel):
    """
    Model for refresh token requests.
    """
    refresh_token: str


class RefreshTokenResponse(SQLModel):
    """
    Response model for refresh token operations.
    """
    access_token: str
    refresh_token: Optional[str] = None  # Optional new refresh token
    token_type: str = "bearer"
    expires_in: int  # Access token expiration in seconds


class RevokeTokenRequest(SQLModel):
    """
    Model for token revocation requests.
    """
    refresh_token: Optional[str] = None  # If not provided, revoke all user's tokens


class PasswordResetToken(SQLModel, table=True):
    """
    SQLModel PasswordResetToken table for managing password reset tokens.
    
    Stores one-time use tokens for password reset functionality.
    """
    __tablename__ = "password_reset_tokens"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    token: str = Field(unique=True, index=True, default_factory=lambda: str(uuid.uuid4()))
    user_id: int = Field(foreign_key="users.id")
    expires_at: datetime
    is_used: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        arbitrary_types_allowed = True


class ForgotPasswordRequest(SQLModel):
    """
    Model for forgot password requests.
    """
    email: EmailStr


class ForgotPasswordResponse(SQLModel):
    """
    Response model for forgot password requests.
    """
    message: str
    # In dev mode, include the token for testing
    token: Optional[str] = None


class ResetPasswordRequest(SQLModel):
    """
    Model for reset password requests.
    """
    token: str
    new_password: str
    
    @validator('new_password')
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        return v


class ResetPasswordResponse(SQLModel):
    """
    Response model for reset password requests.
    """
    message: str


class OAuthAccount(SQLModel, table=True):
    """
    SQLModel OAuthAccount table for storing OAuth provider accounts.
    
    Links users to their social media accounts for OAuth login.
    """
    __tablename__ = "oauth_accounts"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="users.id")
    provider: str = Field(index=True, max_length=50)  # 'google', 'github', etc.
    provider_id: str = Field(index=True, max_length=255)  # Unique ID from provider
    email: str = Field(max_length=255)  # Email from provider
    name: Optional[str] = Field(default=None, max_length=255)
    avatar_url: Optional[str] = Field(default=None, max_length=500)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = Field(default=None)

    class Config:
        arbitrary_types_allowed = True


class OAuthLoginRequest(SQLModel):
    """
    Model for OAuth login callback data.
    """
    code: str
    state: Optional[str] = None


class OAuthLoginResponse(SQLModel):
    """
    Response model for OAuth login operations.
    """
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # Access token expiration in seconds
    user: UserResponse
    is_new_user: bool = False  # True if this is the first login