"""
Minimal FastAPI application demonstrating AuthManager JWT functionality.

This app provides a simple /auth/token endpoint that authenticates
a hardcoded user (username: alice, password: secret) and returns a JWT token.
"""

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel

from fastapi_authkit.auth.manager import AuthManager
from fastapi_authkit.core.config import AuthConfig

# Initialize FastAPI app
app = FastAPI(
    title="FastAPI AuthKit - Minimal JWT Example",
    description="Minimal example demonstrating JWT token authentication",
    version="0.1.0",
)

# Configuration
config = AuthConfig()
auth_manager = AuthManager(config)

# OAuth2 scheme for token extraction
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


class TokenResponse(BaseModel):
    """Token response model."""
    access_token: str
    token_type: str
    expires_in: int


class UserInfo(BaseModel):
    """User information model."""
    username: str
    user_id: int
    is_active: bool


@app.get("/")
def read_root():
    """Root endpoint."""
    return {
        "message": "FastAPI AuthKit - Minimal JWT Example",
        "version": "0.1.0",
        "endpoints": {
            "token": "/auth/token",
            "protected": "/protected",
            "docs": "/docs"
        }
    }


@app.post("/auth/token", response_model=TokenResponse)
def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
    """
    Authenticate user and return access token.
    
    Hardcoded user: username="alice", password="secret"
    """
    # Authenticate against hardcoded user
    user_data = auth_manager.authenticate_hardcoded_user(
        form_data.username, 
        form_data.password
    )
    
    if not user_data:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Create token payload
    token_payload = {
        "sub": str(user_data["user_id"]),
        "username": user_data["username"],
        "is_active": user_data["is_active"]
    }
    
    # Generate access token
    access_token = auth_manager.create_access_token(token_payload)
    
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=config.access_token_expire_minutes * 60,  # Convert to seconds
    )


@app.get("/protected", response_model=UserInfo)
def get_protected_resource(token: str = Depends(oauth2_scheme)):
    """
    Protected endpoint that requires valid JWT token.
    """
    # Verify the token
    payload = auth_manager.verify_access_token(token)
    
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Extract user info from token payload
    return UserInfo(
        username=payload.get("username"),
        user_id=int(payload.get("sub")),
        is_active=payload.get("is_active", False)
    )


@app.get("/verify-token")
def verify_token_endpoint(token: str):
    """
    Utility endpoint to verify a token manually (for testing).
    """
    payload = auth_manager.verify_access_token(token)
    
    if payload is None:
        return {"valid": False, "error": "Invalid or expired token"}
    
    return {
        "valid": True,
        "payload": payload
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "minimal_app:app",
        host="127.0.0.1",
        port=8000,
        reload=True,
    )