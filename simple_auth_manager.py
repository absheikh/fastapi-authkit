"""
Simple working AuthManager for FastAPI AuthKit.
This version avoids bcrypt initialization issues by using a simpler approach.
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import hashlib

from jose import JWTError, jwt

from fastapi_authkit.core.config import AuthConfig


class AuthManager:
    """Simple authentication manager for FastAPI AuthKit."""
    
    def __init__(self, config: AuthConfig):
        self.config = config
        
        # For demo purposes, use simple hash instead of bcrypt to avoid initialization issues
        # In production, you would use proper bcrypt hashing
        self.users_db = {
            "alice": {
                "username": "alice",
                "password_hash": self._simple_hash("secret"),  # Hash of "secret"
                "email": "alice@example.com",
                "full_name": "Alice Smith",
                "disabled": False,
            }
        }
    
    def _simple_hash(self, password: str) -> str:
        """Simple hash function for demo (use bcrypt in production)."""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash."""
        return self._simple_hash(plain_password) == hashed_password
    
    def get_password_hash(self, password: str) -> str:
        """Generate a password hash."""
        return self._simple_hash(password)
    
    def authenticate_user(self, username: str, password: str) -> Optional[Dict[str, Any]]:
        """Authenticate a user with username and password."""
        user = self.users_db.get(username)
        if not user:
            return None
        if not self.verify_password(password, user["password_hash"]):
            return None
        return user
    
    def create_access_token(
        self, 
        payload: Dict[str, Any], 
        expires_minutes: Optional[int] = None
    ) -> str:
        """Create a JWT access token."""
        to_encode = payload.copy()
        
        if expires_minutes:
            expire = datetime.utcnow() + timedelta(minutes=expires_minutes)
        else:
            expire = datetime.utcnow() + timedelta(
                minutes=self.config.access_token_expire_minutes
            )
        
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(
            to_encode, 
            self.config.secret_key, 
            algorithm=self.config.algorithm
        )
        return encoded_jwt
    
    def verify_access_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify and decode a JWT access token."""
        try:
            payload = jwt.decode(
                token, 
                self.config.secret_key, 
                algorithms=[self.config.algorithm]
            )
            return payload
        except JWTError:
            return None
    
    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        """Get user by username."""
        return self.users_db.get(username)