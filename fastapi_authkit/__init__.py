"""
FastAPI AuthKit - A comprehensive authentication and authorization toolkit for FastAPI applications.

This package provides:
- User authentication with JWT tokens
- Role-based access control (RBAC)
- Social authentication (Google, GitHub, etc.)
- Password reset flows
- Two-factor authentication
- CLI tools for project scaffolding
"""

__version__ = "0.1.0"
__author__ = "FastAPI AuthKit Contributors"
__email__ = "contributors@fastapi-authkit.dev"

from .auth.manager import AuthManager
from .core.config import AuthConfig

__all__ = [
    "AuthManager",
    "AuthConfig",
]