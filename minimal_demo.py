#!/usr/bin/env python3
"""
Minimal FastAPI Authentication Demo

A working demonstration of JWT authentication with the simple AuthManager.
"""

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from pydantic import BaseModel
from pydantic_settings import BaseSettings
from jose import JWTError, jwt
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm

# Configuration
class AuthConfig(BaseSettings):
    secret_key: str = "demo-secret-key-change-in-production-12345"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

# Simple AuthManager
class SimpleAuthManager:
    def __init__(self, config: AuthConfig):
        self.config = config
        # Demo user: alice / secret
        self.users_db = {
            "alice": {
                "username": "alice",
                "password_hash": hashlib.sha256("secret".encode()).hexdigest(),
                "email": "alice@example.com",
                "full_name": "Alice Smith",
                "disabled": False
            }
        }
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return hashlib.sha256(plain_password.encode()).hexdigest() == hashed_password
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        user = self.users_db.get(username)
        if not user or not self.verify_password(password, user["password_hash"]):
            return None
        return user
    
    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        return self.users_db.get(username)
    
    def create_access_token(self, data: Dict[str, Any], expires_minutes: Optional[int] = None) -> str:
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(minutes=expires_minutes or self.config.access_token_expire_minutes)
        to_encode.update({"exp": expire})
        return jwt.encode(to_encode, self.config.secret_key, algorithm=self.config.algorithm)
    
    def verify_access_token(self, token: str) -> Optional[Dict[str, Any]]:
        try:
            return jwt.decode(token, self.config.secret_key, algorithms=[self.config.algorithm])
        except JWTError:
            return None

# Initialize
config = AuthConfig()
auth_manager = SimpleAuthManager(config)
app = FastAPI(title="FastAPI AuthKit Demo", version="1.0.0")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")

# Models
class Token(BaseModel):
    access_token: str
    token_type: str

class User(BaseModel):
    username: str
    email: str
    full_name: str

# Dependency
async def get_current_user(token: str = Depends(oauth2_scheme)) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    payload = auth_manager.verify_access_token(token)
    if not payload:
        raise credentials_exception
    
    username = payload.get("sub")
    if not username:
        raise credentials_exception
    
    user_data = auth_manager.get_user(username)
    if not user_data:
        raise credentials_exception
    
    return User(
        username=user_data["username"],
        email=user_data["email"],
        full_name=user_data["full_name"]
    )

# Routes
@app.get("/")
async def root():
    return {
        "message": "FastAPI AuthKit Demo is running!",
        "login": "POST /auth/token (username: alice, password: secret)",
        "docs": "/docs"
    }

@app.post("/auth/token", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    user = auth_manager.authenticate_user(form_data.username, form_data.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = auth_manager.create_access_token(data={"sub": user["username"]})
    return Token(access_token=access_token, token_type="bearer")

@app.get("/protected")
async def protected_route(current_user: User = Depends(get_current_user)):
    return {
        "message": f"Hello {current_user.full_name}!",
        "user": current_user.dict(),
        "note": "This route requires authentication"
    }

@app.get("/user/me", response_model=User)
async def read_users_me(current_user: User = Depends(get_current_user)):
    return current_user

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("minimal_demo:app", host="127.0.0.1", port=8002, reload=True)