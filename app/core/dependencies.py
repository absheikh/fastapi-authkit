"""
FastAPI dependencies for authentication and user management.

This module provides reusable dependencies for:
- JWT token verification
- User authentication and authorization
- Database session management
"""

from typing import Annotated

from fastapi import HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer

from app.models.user import User
from app.database.session import SessionDep
from app.auth import DatabaseAuthManager, AuthConfig

# Configuration and OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")
config = AuthConfig()
auth_manager = DatabaseAuthManager(config)


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    session: SessionDep
) -> User:
    """
    Get current user from JWT token.
    
    This dependency:
    1. Extracts JWT token from Authorization header
    2. Validates the token signature and expiration
    3. Extracts user ID from token payload
    4. Retrieves user from database
    5. Verifies user is active
    
    Args:
        token: JWT access token from Authorization header
        session: Database session dependency
        
    Returns:
        User: The authenticated user object
        
    Raises:
        HTTPException: 401 if token is invalid, expired, or user not found/inactive
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # Verify JWT token
    payload = auth_manager.verify_access_token(token)
    if not payload:
        raise credentials_exception
    
    # Extract user ID from token
    user_id = payload.get("sub")
    if not user_id:
        raise credentials_exception
    
    # Convert to integer
    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        raise credentials_exception
    
    # Get user from database
    user = auth_manager.get_user_by_id(session, user_id)
    if not user:
        raise credentials_exception
        
    # Check if user is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Inactive user"
        )
    
    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)]
) -> User:
    """
    Ensure current user is active.
    
    This is a wrapper dependency that adds an extra layer of
    active user verification (though get_current_user already checks this).
    
    Args:
        current_user: User from get_current_user dependency
        
    Returns:
        User: The authenticated and active user
        
    Raises:
        HTTPException: 400 if user is inactive
    """
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    return current_user


async def require_admin_user(
    current_user: Annotated[User, Depends(get_current_user)]
) -> User:
    """
    Require current user to have admin role.
    
    Args:
        current_user: User from get_current_user dependency
        
    Returns:
        User: The authenticated admin user
        
    Raises:
        HTTPException: 403 if user is not admin
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user


# Type aliases for cleaner endpoint signatures
CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentActiveUser = Annotated[User, Depends(get_current_active_user)]
AdminUser = Annotated[User, Depends(require_admin_user)]