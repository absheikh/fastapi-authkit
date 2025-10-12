"""
FastAPI AuthKit Application with SQLModel Database Integration.

This application provides:
- User registration with database persistence
- JWT-based authentication with refresh tokens
- Protected routes with database-backed user verification
- Complete CRUD operations for user management
"""

from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlmodel import Session

from app.models.user import (
    User, UserCreate, UserResponse, TokenResponse, UserLogin,
    RefreshTokenRequest, RefreshTokenResponse, RevokeTokenRequest,
    ForgotPasswordRequest, ForgotPasswordResponse, ResetPasswordRequest, ResetPasswordResponse,
    PasswordResetToken, OAuthAccount, OAuthLoginRequest, OAuthLoginResponse  # Import for table creation
)
from app.email import ConsoleEmailSender, EmailSender
from app.database import get_session, init_database
from app.database.session import SessionDep
from app.auth import DatabaseAuthManager, AuthConfig
from app.core.dependencies import (
    CurrentUser, CurrentActiveUser, AdminUser, ModeratorUser, AdminOrModeratorUser,
    RegularUser, require_role, require_any_role, oauth2_scheme
)
from app.oauth import OAuthService

# Configuration
config = AuthConfig()
auth_manager = DatabaseAuthManager(config)
email_sender: EmailSender = ConsoleEmailSender(print_tokens=True)  # Dev mode with token printing

# OAuth Configuration
oauth_service = OAuthService(auth_manager)

# Configure OAuth providers (using placeholder values - should be from environment)
try:
    import os
    google_client_id = os.getenv("GOOGLE_CLIENT_ID", "placeholder-google-client-id")
    google_client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "placeholder-google-secret")
    google_redirect_uri = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/oauth/google/callback")
    
    github_client_id = os.getenv("GITHUB_CLIENT_ID", "placeholder-github-client-id") 
    github_client_secret = os.getenv("GITHUB_CLIENT_SECRET", "placeholder-github-secret")
    github_redirect_uri = os.getenv("GITHUB_REDIRECT_URI", "http://localhost:8000/auth/oauth/github/callback")
    
    if google_client_id != "placeholder-google-client-id":
        oauth_service.configure_google(google_client_id, google_client_secret, google_redirect_uri)
    
    if github_client_id != "placeholder-github-client-id":
        oauth_service.configure_github(github_client_id, github_client_secret, github_redirect_uri)
        
except Exception as e:
    print(f"⚠️  OAuth configuration warning: {e}")
    print("OAuth endpoints will return configuration errors until providers are properly configured")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    print("🚀 Starting FastAPI AuthKit with Database...")
    init_database()
    yield
    # Shutdown
    print("🔄 Shutting down FastAPI AuthKit...")


# FastAPI app with lifespan events
app = FastAPI(
    title="FastAPI AuthKit with SQLModel",
    description="JWT Authentication system with database persistence",
    version="2.0.0",
    lifespan=lifespan
)


# Dependencies are now imported from app.core.dependencies


# Routes
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information"""
    return {
        "message": "FastAPI AuthKit with SQLModel Database",
        "version": "2.0.0",
        "features": [
            "User registration with database persistence",
            "JWT authentication with refresh tokens",
            "SQLModel-based user management",
            "Protected routes with database verification"
        ],
        "endpoints": {
            "register": "POST /auth/register",
            "login": "POST /auth/token",
            "user_info": "GET /user/me",
            "docs": "/docs"
        },
        "database": "SQLite (dev.db)"
    }


@app.post("/auth/register", response_model=UserResponse, tags=["Authentication"])
async def register_user(user_create: UserCreate, session: SessionDep):
    """
    Register a new user.
    
    Creates a new user account with:
    - Email validation and uniqueness check
    - Username validation and uniqueness check  
    - Password hashing for secure storage
    - Database persistence
    """
    try:
        user = auth_manager.create_user(session, user_create)
        return UserResponse(
            id=user.id,
            email=user.email,
            username=user.username,
            is_active=user.is_active,
            role=user.role,
            created_at=user.created_at,
            updated_at=user.updated_at
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@app.post("/auth/token", response_model=TokenResponse, tags=["Authentication"])
async def login_for_access_token(
    session: SessionDep,
    form_data: OAuth2PasswordRequestForm = Depends()
):
    """
    Authenticate user and return JWT tokens.
    
    Accepts username or email with password and returns:
    - Access token (JWT) for API authentication
    - Refresh token (UUID) for token renewal
    - Token type and expiration information
    """
    # Authenticate user
    user = auth_manager.authenticate_user(
        session, 
        form_data.username, 
        form_data.password
    )
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create tokens using new method
    tokens = auth_manager.create_login_tokens(session, user)
    
    return TokenResponse(**tokens)


@app.post("/auth/login", response_model=TokenResponse, tags=["Authentication"])
async def login_with_json(user_login: UserLogin, session: SessionDep):
    """
    Alternative JSON-based login endpoint.
    
    Same functionality as /auth/token but accepts JSON input
    instead of form data.
    """
    user = auth_manager.authenticate_user(
        session, 
        user_login.username, 
        user_login.password
    )
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password"
        )
    
    # Create tokens using new method
    tokens = auth_manager.create_login_tokens(session, user)
    
    return TokenResponse(**tokens)


@app.post("/auth/refresh", response_model=RefreshTokenResponse, tags=["Authentication"])
async def refresh_token(request: RefreshTokenRequest, session: SessionDep):
    """
    Refresh access token using a valid refresh token.
    
    Args:
        request: Refresh token request with token
        session: Database session
        
    Returns:
        New access token with expiry information
        
    Raises:
        401: If refresh token is invalid, expired, or revoked
    """
    # Verify refresh token
    refresh_token = auth_manager.verify_refresh_token(session, request.refresh_token)
    if not refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token"
        )
    
    # Get user for new access token
    user = session.get(User, refresh_token.user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found"
        )
    
    # Create new access token
    access_token_data = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role.value if user.role else "user"
    }
    access_token = auth_manager.create_access_token(access_token_data)
    
    return RefreshTokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=config.access_token_expire_minutes * 60
    )


@app.post("/auth/revoke", tags=["Authentication"])
async def revoke_refresh_tokens(
    request: RevokeTokenRequest, 
    current_user: CurrentUser, 
    session: SessionDep
):
    """
    Revoke user's refresh tokens.
    
    Args:
        request: Revoke request (can specify single token or revoke all)
        current_user: Current authenticated user
        session: Database session
        
    Returns:
        Success message with count of revoked tokens
        
    Note:
        If refresh_token is provided, only that token is revoked.
        If not provided, all user's refresh tokens are revoked.
    """
    if request.refresh_token:
        # Revoke specific token
        success = auth_manager.revoke_refresh_token(session, request.refresh_token)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Refresh token not found"
            )
        return {"message": "Refresh token revoked successfully", "revoked_count": 1}
    else:
        # Revoke all user's tokens
        count = auth_manager.revoke_user_refresh_tokens(session, current_user.id)
        return {"message": f"All refresh tokens revoked successfully", "revoked_count": count}


@app.post("/auth/forgot-password", response_model=ForgotPasswordResponse, tags=["Authentication"])
async def forgot_password(request: ForgotPasswordRequest, session: SessionDep):
    """
    Initiate password reset process.
    
    Args:
        request: Forgot password request with email
        session: Database session
        
    Returns:
        Success message with optional token (dev mode)
        
    Note:
        In dev mode, the reset token is included in the response for testing.
        In production, only the success message would be returned.
    """
    # Find user by email
    user = auth_manager.get_user_by_email(session, request.email)
    
    # Always return success for security (don't reveal if email exists)
    response = ForgotPasswordResponse(
        message="If your email is registered, you will receive a password reset link."
    )
    
    if user and user.is_active:
        # Create reset token
        reset_token = auth_manager.create_reset_token(session, user)
        
        # Send email
        email_sent = await auth_manager.send_password_reset_email(email_sender, user, reset_token)
        
        if email_sent:
            # In dev mode, include token in response for testing
            response.token = reset_token.token
        else:
            # Log error but still return success for security
            print(f"Failed to send password reset email to {user.email}")
    
    return response


@app.post("/auth/reset-password", response_model=ResetPasswordResponse, tags=["Authentication"])
async def reset_password(request: ResetPasswordRequest, session: SessionDep):
    """
    Reset user password using reset token.
    
    Args:
        request: Reset password request with token and new password
        session: Database session
        
    Returns:
        Success message
        
    Raises:
        400: If token is invalid or expired
    """
    success = auth_manager.reset_password(session, request.token, request.new_password)
    
    if not success:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )
    
    return ResetPasswordResponse(
        message="Password has been reset successfully. Please log in with your new password."
    )


# OAuth Endpoints

@app.get("/auth/oauth/{provider}/login", tags=["OAuth"])
async def oauth_login(provider: str, redirect_after: str = None):
    """
    Initiate OAuth login flow with a provider.
    
    Args:
        provider: OAuth provider name ('google' or 'github')
        redirect_after: Optional URL to redirect to after successful login
        
    Returns:
        Authorization URL to redirect user to provider
        
    Raises:
        400: If provider is not configured or supported
    """
    try:
        authorization_url = oauth_service.generate_authorization_url(provider, redirect_after)
        return {
            "authorization_url": authorization_url,
            "provider": provider,
            "instructions": f"Redirect user to the authorization URL to complete {provider} login"
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@app.post("/auth/oauth/google/callback", response_model=OAuthLoginResponse, tags=["OAuth"])
async def google_oauth_callback(request: OAuthLoginRequest, session: SessionDep):
    """
    Handle Google OAuth callback.
    
    Args:
        request: OAuth callback data with code and state
        session: Database session
        
    Returns:
        OAuth login response with tokens and user info
        
    Raises:
        400: If OAuth flow fails or provider returns error
    """
    try:
        response = await oauth_service.handle_oauth_callback(
            session, "google", request.code, request.state
        )
        return response
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Google OAuth error: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"OAuth callback failed: {str(e)}"
        )


@app.post("/auth/oauth/github/callback", response_model=OAuthLoginResponse, tags=["OAuth"])
async def github_oauth_callback(request: OAuthLoginRequest, session: SessionDep):
    """
    Handle GitHub OAuth callback.
    
    Args:
        request: OAuth callback data with code and state
        session: Database session
        
    Returns:
        OAuth login response with tokens and user info
        
    Raises:
        400: If OAuth flow fails or provider returns error
    """
    try:
        response = await oauth_service.handle_oauth_callback(
            session, "github", request.code, request.state
        )
        return response
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"GitHub OAuth error: {str(e)}"
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"OAuth callback failed: {str(e)}"
        )


@app.get("/auth/oauth/providers", tags=["OAuth"])
async def get_oauth_providers():
    """
    Get list of available OAuth providers.
    
    Returns:
        List of configured OAuth provider names
    """
    providers = oauth_service.get_available_providers()
    return {
        "providers": providers,
        "available": len(providers) > 0,
        "message": "Use /auth/oauth/{provider}/login to initiate OAuth flow" if providers else "No OAuth providers configured"
    }


@app.get("/user/me", response_model=UserResponse, tags=["User"])
async def read_users_me(current_user: CurrentUser):
    """Get current user information"""
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        username=current_user.username,
        is_active=current_user.is_active,
        role=current_user.role,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at
    )


@app.get("/me", response_model=UserResponse, tags=["User"])
async def get_me(current_user: CurrentUser):
    """
    Get current authenticated user's profile information.
    
    Returns the current user's public fields including:
    - User ID and basic profile information
    - Account status and role
    - Creation and update timestamps
    
    Requires valid JWT token in Authorization header.
    Returns 401 if token is missing, invalid, or expired.
    """
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        username=current_user.username,
        is_active=current_user.is_active,
        role=current_user.role,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at
    )


@app.get("/protected", tags=["Protected"])
async def protected_route(current_user: CurrentUser):
    """Example protected route requiring authentication"""
    return {
        "message": f"Hello {current_user.username}! This is a protected route.",
        "user_id": current_user.id,
        "role": current_user.role,
        "access_level": "authenticated"
    }


@app.get("/admin", tags=["Admin"])
async def admin_route(current_user: AdminUser):
    """Admin-only protected route"""
    return {
        "message": f"Welcome admin {current_user.username}!",
        "admin_data": "This is admin-only content",
        "user_role": current_user.role.value,
        "endpoint": "/admin"
    }


@app.get("/moderator", tags=["Moderator"])
async def moderator_route(current_user: ModeratorUser):
    """Moderator-only protected route"""
    return {
        "message": f"Welcome moderator {current_user.username}!",
        "moderator_data": "This is moderator-only content",
        "user_role": current_user.role.value,
        "endpoint": "/moderator"
    }


@app.get("/admin-or-moderator", tags=["Admin", "Moderator"])
async def admin_or_moderator_route(current_user: AdminOrModeratorUser):
    """Route accessible by both admin and moderator roles"""
    return {
        "message": f"Welcome {current_user.role.value} {current_user.username}!",
        "privileged_data": "This content is available to admins and moderators",
        "user_role": current_user.role.value,
        "endpoint": "/admin-or-moderator"
    }


@app.get("/user-only", tags=["User"])
async def user_only_route(current_user: RegularUser):
    """Route accessible only by regular users (not admin or moderator)"""
    return {
        "message": f"Welcome regular user {current_user.username}!",
        "user_data": "This is regular user content",
        "user_role": current_user.role.value,
        "endpoint": "/user-only"
    }


@app.get("/users", response_model=list[UserResponse], tags=["Admin"])
async def list_users(
    current_user: AdminUser,
    session: SessionDep,
    skip: int = 0,
    limit: int = 100
):
    """List all users (admin only)"""
    
    from sqlmodel import select
    statement = select(User).offset(skip).limit(limit)
    users = session.exec(statement).all()
    
    return [
        UserResponse(
            id=user.id,
            email=user.email,
            username=user.username,
            is_active=user.is_active,
            role=user.role,
            created_at=user.created_at,
            updated_at=user.updated_at
        )
        for user in users
    ]


@app.get("/public", tags=["Public"])
async def public_route():
    """Public route - no authentication required"""
    return {
        "message": "This is a public route accessible to everyone",
        "database_info": "Using SQLModel with SQLite",
        "registration": "POST /auth/register to create an account"
    }


if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting FastAPI AuthKit with Database...")
    uvicorn.run("app_with_db:app", host="127.0.0.1", port=8004, reload=True)