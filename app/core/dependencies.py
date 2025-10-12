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

from app.models.user import User, UserRole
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
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied. Required role: {UserRole.ADMIN.value}, current role: {current_user.role.value}"
        )
    return current_user


def require_role(required_role: str):
    """
    Create a dependency that requires a specific user role.
    
    This is a dependency factory that returns a dependency function
    which checks if the current user has the required role.
    
    Args:
        required_role: The role required (e.g., "admin", "user", "moderator")
        
    Returns:
        Dependency function that checks user role
        
    Example:
        @app.get("/admin-only")
        async def admin_endpoint(user: Annotated[User, Depends(require_role("admin"))]):
            return {"message": "Admin access granted"}
    """
    async def role_checker(
        current_user: Annotated[User, Depends(get_current_user)]
    ) -> User:
        # Convert string to enum for comparison
        try:
            required_role_enum = UserRole(required_role.lower())
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Invalid role configuration: {required_role}"
            )
        
        if current_user.role != required_role_enum:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role: {required_role_enum.value}, current role: {current_user.role.value}"
            )
        
        return current_user
    
    return role_checker


def require_any_role(*roles: str):
    """
    Create a dependency that requires any of the specified user roles.
    
    Args:
        *roles: Variable number of role strings that are allowed
        
    Returns:
        Dependency function that checks if user has any of the specified roles
        
    Example:
        @app.get("/admin-or-moderator")
        async def privileged_endpoint(
            user: Annotated[User, Depends(require_any_role("admin", "moderator"))]
        ):
            return {"message": "Privileged access granted"}
    """
    async def role_checker(
        current_user: Annotated[User, Depends(get_current_user)]
    ) -> User:
        # Convert strings to enums for comparison
        try:
            allowed_roles = [UserRole(role.lower()) for role in roles]
        except ValueError as e:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Invalid role configuration: {e}"
            )
        
        if current_user.role not in allowed_roles:
            allowed_role_values = [role.value for role in allowed_roles]
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required roles: {allowed_role_values}, current role: {current_user.role.value}"
            )
        
        return current_user
    
    return role_checker


# Type aliases for cleaner endpoint signatures
CurrentUser = Annotated[User, Depends(get_current_user)]
CurrentActiveUser = Annotated[User, Depends(get_current_active_user)]
AdminUser = Annotated[User, Depends(require_admin_user)]

# Role-specific type aliases using the new require_role dependency
RegularUser = Annotated[User, Depends(require_role("user"))]
ModeratorUser = Annotated[User, Depends(require_role("moderator"))]

# Multi-role type aliases
AdminOrModeratorUser = Annotated[User, Depends(require_any_role("admin", "moderator"))]