"""FastAPI dependencies for authentication."""

from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlmodel import Session

from ..core.config import AuthConfig
from ..core.security import SecurityManager
from ..models.user import User
from .manager import AuthManager

security = HTTPBearer()


def get_auth_config() -> AuthConfig:
    """Get authentication configuration."""
    return AuthConfig()


def get_security_manager(config: AuthConfig = Depends(get_auth_config)) -> SecurityManager:
    """Get security manager instance."""
    return SecurityManager(config)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    security_manager: SecurityManager = Depends(get_security_manager),
    session: Session = Depends(),  # This will need to be configured with the database
) -> User:
    """Get the current authenticated user."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # Verify token
    payload = security_manager.verify_token(credentials.credentials)
    if payload is None:
        raise credentials_exception
    
    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_exception
    
    # Get user from database
    try:
        user_id_int = int(user_id)
    except ValueError:
        raise credentials_exception
    
    user = session.get(User, user_id_int)
    if user is None:
        raise credentials_exception
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    
    return user


def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Get current active user (alias for backward compatibility)."""
    return current_user


def require_auth(
    current_user: User = Depends(get_current_user),
) -> User:
    """Require authentication (alias for get_current_user)."""
    return current_user


def require_superuser(
    current_user: User = Depends(get_current_user),
) -> User:
    """Require superuser privileges."""
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user