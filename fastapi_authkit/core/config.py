"""Configuration settings for FastAPI AuthKit."""

from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class AuthConfig(BaseSettings):
    """Configuration for FastAPI AuthKit authentication."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    
    # Database settings
    database_url: str = Field(
        default="sqlite:///./authkit.db",
        description="Database URL for SQLModel"
    )
    
    # JWT settings
    secret_key: str = Field(
        default="your-secret-key-change-this-in-production-use-openssl-rand-hex-32",
        description="Secret key for JWT token signing"
    )
    algorithm: str = Field(
        default="HS256",
        description="Algorithm for JWT token signing"
    )
    access_token_expire_minutes: int = Field(
        default=30,
        description="Access token expiration time in minutes"
    )
    refresh_token_expire_days: int = Field(
        default=30,
        description="Refresh token expiration time in days"
    )
    
    # Security settings
    password_min_length: int = Field(
        default=8,
        description="Minimum password length"
    )
    password_require_uppercase: bool = Field(
        default=True,
        description="Require uppercase letters in passwords"
    )
    password_require_lowercase: bool = Field(
        default=True,
        description="Require lowercase letters in passwords"
    )
    password_require_numbers: bool = Field(
        default=True,
        description="Require numbers in passwords"
    )
    password_require_special: bool = Field(
        default=False,
        description="Require special characters in passwords"
    )
    
    # Email settings
    smtp_server: Optional[str] = Field(
        default=None,
        description="SMTP server for sending emails"
    )
    smtp_port: int = Field(
        default=587,
        description="SMTP port"
    )
    smtp_username: Optional[str] = Field(
        default=None,
        description="SMTP username"
    )
    smtp_password: Optional[str] = Field(
        default=None,
        description="SMTP password"
    )
    smtp_use_tls: bool = Field(
        default=True,
        description="Use TLS for SMTP"
    )
    from_email: Optional[str] = Field(
        default=None,
        description="From email address"
    )
    
    # Application settings
    app_name: str = Field(
        default="FastAPI AuthKit App",
        description="Application name"
    )
    app_url: str = Field(
        default="http://localhost:8000",
        description="Application URL"
    )
    
    # Development settings
    debug: bool = Field(
        default=False,
        description="Debug mode"
    )
    reload: bool = Field(
        default=False,
        description="Auto-reload on code changes"
    )