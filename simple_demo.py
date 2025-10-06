"""
Simple working FastAPI application demonstrating AuthManager functionality.

This app provides authentication using a simple AuthManager implementation
that avoids bcrypt initialization issues.
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import Optional

from fastapi_authkit.core.config import AuthConfig
from simple_auth_manager import AuthManager

# Configuration
config = AuthConfig(
    secret_key="simple-demo-secret-key-change-in-production",
    access_token_expire_minutes=30
)
auth_manager = AuthManager(config)

# FastAPI app
app = FastAPI(
    title="FastAPI AuthKit - Simple AuthManager Demo",
    description="Working demo of AuthManager with JWT token authentication",
    version="1.0.0"
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


class Token(BaseModel):
    """Token response model."""
    access_token: str
    token_type: str
    expires_in: int


class User(BaseModel):
    """User model for responses."""
    username: str
    email: str
    full_name: str
    disabled: bool


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "FastAPI AuthKit - Simple AuthManager Demo",
        "version": "1.0.0",
        "available_endpoints": [
            "POST /auth/token - Get access token",
            "GET /auth/me - Get current user (protected)",
            "GET /protected - Protected route example",
        ],
        "test_credentials": {
            "username": "alice",
            "password": "secret"
        },
        "instructions": [
            "1. POST to /auth/token with username=alice, password=secret",
            "2. Use the returned access_token as Authorization: Bearer <token>",
            "3. Access protected routes like /auth/me or /protected"
        ]
    }


@app.post("/auth/token", response_model=Token)
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Login endpoint that returns a JWT access token.
    
    Test with:
    - username: alice
    - password: secret
    """
    user = auth_manager.authenticate_user(form_data.username, form_data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create token payload
    token_payload = {
        "sub": user["username"],
        "username": user["username"],
        "email": user["email"],
        "full_name": user["full_name"]
    }
    
    access_token = auth_manager.create_access_token(token_payload)
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=config.access_token_expire_minutes * 60
    )


async def get_current_user(token: str = Depends(oauth2_scheme)):
    """Get current user from JWT token."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    payload = auth_manager.verify_access_token(token)
    if payload is None:
        raise credentials_exception
    
    username: str = payload.get("sub")
    if username is None:
        raise credentials_exception
    
    user = auth_manager.get_user(username)
    if user is None:
        raise credentials_exception
    
    return user


@app.get("/auth/me", response_model=User)
async def read_users_me(current_user: dict = Depends(get_current_user)):
    """Get current user information (protected route)."""
    return User(
        username=current_user["username"],
        email=current_user["email"],
        full_name=current_user["full_name"],
        disabled=current_user["disabled"]
    )


@app.get("/protected")
async def protected_route(current_user: dict = Depends(get_current_user)):
    """Example protected route."""
    return {
        "message": f"Hello {current_user['full_name']}! This is a protected route.",
        "user": current_user["username"],
        "email": current_user["email"],
        "access_granted": True,
        "timestamp": "2025-10-06T12:00:00Z"
    }


@app.get("/public")
async def public_route():
    """Example public route (no authentication required)."""
    return {
        "message": "This is a public route, no authentication required.",
        "access": "public",
        "info": "Anyone can access this endpoint without a token."
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "simple_demo:app",
        host="127.0.0.1",
        port=8002,
        reload=True
    )