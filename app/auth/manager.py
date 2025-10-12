"""
Enhanced AuthManager with database integration.

This module provides authentication services with SQLModel database persistence:
- User registration and authentication
- Password hashing and verification
- JWT token management with refresh tokens
- Database-backed user storage
"""

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any

from sqlmodel import Session, select
from jose import JWTError, jwt
from pydantic_settings import BaseSettings

from ..models.user import User, UserCreate, RefreshToken, UserRole


class AuthConfig(BaseSettings):
    """Authentication configuration with environment variable support"""
    secret_key: str = secrets.token_urlsafe(32)
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 30

    class Config:
        env_file = ".env"
        extra = "ignore"  # Ignore extra environment variables


class DatabaseAuthManager:
    """
    Enhanced AuthManager with database integration.
    
    Provides user management and authentication services with SQLModel persistence.
    """
    
    def __init__(self, config: AuthConfig):
        self.config = config
    
    def _hash_password(self, password: str) -> str:
        """Hash password using SHA256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        return self._hash_password(plain_password) == hashed_password
    
    def get_password_hash(self, password: str) -> str:
        """Get password hash for storage"""
        return self._hash_password(password)
    
    def create_user(self, session: Session, user_create: UserCreate) -> User:
        """
        Create a new user in the database.
        
        Args:
            session: SQLModel database session
            user_create: User registration data
            
        Returns:
            Created User instance
            
        Raises:
            ValueError: If user already exists
        """
        # Check if user already exists
        existing_user = session.exec(
            select(User).where(
                (User.email == user_create.email) | 
                (User.username == user_create.username)
            )
        ).first()
        
        if existing_user:
            if existing_user.email == user_create.email:
                raise ValueError("Email already registered")
            else:
                raise ValueError("Username already taken")
        
        # Create new user
        hashed_password = self.get_password_hash(user_create.password)
        db_user = User(
            email=user_create.email,
            username=user_create.username,
            password_hash=hashed_password,
            role=user_create.role or UserRole.USER,
            is_active=True
        )
        
        session.add(db_user)
        session.commit()
        session.refresh(db_user)
        
        return db_user
    
    def authenticate_user(self, session: Session, username_or_email: str, password: str) -> Optional[User]:
        """
        Authenticate a user with username/email and password.
        
        Args:
            session: SQLModel database session
            username_or_email: Username or email address
            password: Plain text password
            
        Returns:
            User instance if authentication successful, None otherwise
        """
        # Find user by username or email
        user = session.exec(
            select(User).where(
                (User.username == username_or_email.lower()) | 
                (User.email == username_or_email.lower())
            )
        ).first()
        
        if not user or not user.is_active:
            return None
        
        if not self.verify_password(password, user.password_hash):
            return None
        
        return user
    
    def get_user_by_id(self, session: Session, user_id: int) -> Optional[User]:
        """Get user by ID"""
        return session.get(User, user_id)
    
    def get_user_by_username(self, session: Session, username: str) -> Optional[User]:
        """Get user by username"""
        return session.exec(select(User).where(User.username == username)).first()
    
    def get_user_by_email(self, session: Session, email: str) -> Optional[User]:
        """Get user by email"""
        return session.exec(select(User).where(User.email == email)).first()
    
    def create_access_token(self, data: Dict[str, Any], expires_minutes: Optional[int] = None) -> str:
        """
        Create a JWT access token.
        
        Args:
            data: Token payload data
            expires_minutes: Token expiration in minutes
            
        Returns:
            JWT access token string
        """
        to_encode = data.copy()
        now = datetime.utcnow()
        expire = now + timedelta(
            minutes=expires_minutes or self.config.access_token_expire_minutes
        )
        to_encode.update({
            "exp": expire, 
            "iat": now,  # Issued at time - ensures tokens are unique
            "type": "access"
        })
        
        return jwt.encode(to_encode, self.config.secret_key, algorithm=self.config.algorithm)
    
    def create_refresh_token(self, session: Session, user_id: int, revoke_existing: bool = True) -> RefreshToken:
        """
        Create and store a refresh token with proper jti.
        
        Args:
            session: SQLModel database session
            user_id: User ID for token association
            revoke_existing: Whether to revoke existing tokens (default: True)
            
        Returns:
            RefreshToken instance with jti and token
        """
        # Revoke existing refresh tokens for user if requested
        if revoke_existing:
            existing_tokens = session.exec(
                select(RefreshToken).where(
                    (RefreshToken.user_id == user_id) & 
                    (RefreshToken.is_revoked == False)
                )
            ).all()
            
            for token in existing_tokens:
                token.is_revoked = True
        
        # Create new refresh token with unique jti
        expires_at = datetime.utcnow() + timedelta(days=self.config.refresh_token_expire_days)
        refresh_token = RefreshToken(
            user_id=user_id,
            expires_at=expires_at
            # jti and token are auto-generated via default_factory
        )
        
        session.add(refresh_token)
        session.commit()
        session.refresh(refresh_token)
        
        return refresh_token
    
    def verify_access_token(self, token: str) -> Optional[Dict[str, Any]]:
        """
        Verify and decode a JWT access token.
        
        Args:
            token: JWT token string
            
        Returns:
            Decoded token payload or None if invalid
        """
        try:
            payload = jwt.decode(
                token, 
                self.config.secret_key, 
                algorithms=[self.config.algorithm]
            )
            
            # Check token type
            if payload.get("type") != "access":
                return None
                
            return payload
        except JWTError:
            return None
    
    def verify_refresh_token(self, session: Session, token: str) -> Optional[RefreshToken]:
        """
        Verify a refresh token.
        
        Args:
            session: SQLModel database session
            token: Refresh token string
            
        Returns:
            RefreshToken instance if valid, None otherwise
        """
        refresh_token = session.exec(
            select(RefreshToken).where(RefreshToken.token == token)
        ).first()
        
        if not refresh_token or refresh_token.is_revoked:
            return None
        
        if refresh_token.expires_at < datetime.utcnow():
            # Token expired, revoke it
            refresh_token.is_revoked = True
            session.commit()
            return None
        
        return refresh_token

    def verify_refresh_token_by_jti(self, session: Session, jti: str) -> Optional[RefreshToken]:
        """
        Verify and retrieve a refresh token by JWT ID.
        
        Args:
            session: SQLModel database session
            jti: JWT ID to verify
            
        Returns:
            RefreshToken instance if valid, None otherwise
        """
        refresh_token = session.exec(
            select(RefreshToken).where(RefreshToken.jti == jti)
        ).first()
        
        if not refresh_token or refresh_token.is_revoked:
            return None
        
        if refresh_token.expires_at < datetime.utcnow():
            # Token expired, revoke it
            refresh_token.is_revoked = True
            session.commit()
            return None
        
        return refresh_token
    
    def revoke_refresh_token(self, session: Session, token: str) -> bool:
        """
        Revoke a refresh token.
        
        Args:
            session: SQLModel database session
            token: Refresh token to revoke
            
        Returns:
            True if token was revoked, False if not found
        """
        refresh_token = session.exec(
            select(RefreshToken).where(RefreshToken.token == token)
        ).first()
        
        if refresh_token:
            refresh_token.is_revoked = True
            session.commit()
            return True
        
        return False

    def revoke_user_refresh_tokens(self, session: Session, user_id: int) -> int:
        """
        Revoke all refresh tokens for a user.
        
        Args:
            session: SQLModel database session
            user_id: User ID whose tokens to revoke
            
        Returns:
            Number of tokens revoked
        """
        tokens = session.exec(
            select(RefreshToken).where(
                (RefreshToken.user_id == user_id) & 
                (RefreshToken.is_revoked == False)
            )
        ).all()
        
        count = 0
        for token in tokens:
            token.is_revoked = True
            count += 1
        
        if count > 0:
            session.commit()
        
        return count

    def create_login_tokens(self, session: Session, user: User) -> Dict[str, Any]:
        """
        Create both access and refresh tokens for login.
        
        Args:
            session: SQLModel database session
            user: User instance
            
        Returns:
            Dictionary with access_token, refresh_token, token_type, and expires_in
        """
        # Create access token
        access_token_data = {
            "sub": str(user.id),
            "email": user.email,
            "role": user.role.value if user.role else "user"
        }
        access_token = self.create_access_token(access_token_data)
        
        # Create refresh token in database
        refresh_token = self.create_refresh_token(session, user.id)
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token.token,
            "token_type": "bearer",
            "expires_in": self.config.access_token_expire_minutes * 60
        }