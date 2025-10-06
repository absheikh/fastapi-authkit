#!/usr/bin/env python3
"""
Standalone FastAPI Authentication Demo Server

This demo shows how to use the simple AuthManager for JWT-based authentication.
It provides a complete working example without complex dependencies.
"""

from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from typing import Optional

from simple_auth_manager import AuthManager, AuthConfig

# Configuration
config = AuthConfig(
    secret_key="demo-secret-key-change-in-production",
    algorithm="HS256",
    access_token_expire_minutes=30
)

# Initialize AuthManager
auth_manager = AuthManager(config)

# FastAPI app
app = FastAPI(
    title="FastAPI AuthKit Demo",
    description="A demonstration of JWT-based authentication",
    version="1.0.0"
)

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")

# Response models
class Token(BaseModel):
    access_token: str
    token_type: str
    expires_in: int

class User(BaseModel):
    username: str
    email: str
    full_name: str
    disabled: bool

# Dependency to get current user from token
async def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # Verify token
    payload = auth_manager.verify_access_token(token)
    if payload is None:
        raise credentials_exception
    
    username: str = payload.get("sub")
    if username is None:
        raise credentials_exception
    
    # Get user data
    user_data = auth_manager.get_user(username)
    if user_data is None:
        raise credentials_exception
    
    return User(
        username=user_data["username"],
        email=user_data["email"],
        full_name=user_data["full_name"],
        disabled=user_data["disabled"]
    )

# Routes
@app.get("/", tags=["Root"])
async def root():
    """Root endpoint - public access"""
    return {
        "message": "Welcome to FastAPI AuthKit Demo!",
        "docs": "/docs",
        "authentication": {
            "login": "POST /auth/token",
            "demo_user": {
                "username": "alice",
                "password": "secret"
            }
        }
    }

@app.post("/auth/token", response_model=Token, tags=["Authentication"])
async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Authenticate user and return JWT token
    
    Use the demo credentials:
    - username: alice
    - password: secret
    """
    # Authenticate user
    user = auth_manager.authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create access token
    access_token = auth_manager.create_access_token(
        data={"sub": user["username"]},
        expires_minutes=config.access_token_expire_minutes
    )
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=config.access_token_expire_minutes * 60  # Convert to seconds
    )

@app.get("/protected", tags=["Protected"])
async def protected_route(current_user: User = Depends(get_current_user)):
    """Protected route that requires authentication"""
    return {
        "message": f"Hello {current_user.full_name}! This is a protected route.",
        "user": current_user.dict(),
        "note": "This route requires a valid JWT token"
    }

@app.get("/user/me", response_model=User, tags=["User"])
async def read_users_me(current_user: User = Depends(get_current_user)):
    """Get current user information"""
    return current_user

@app.get("/public", tags=["Public"])
async def public_route():
    """Public route - no authentication required"""
    return {
        "message": "This is a public route accessible to everyone",
        "tip": "Try accessing /protected to see authentication in action"
    }

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting FastAPI AuthKit Demo Server...")
    print("📚 API Documentation: http://127.0.0.1:8000/docs")
    print("🔐 Demo Login: username=alice, password=secret")
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=True)