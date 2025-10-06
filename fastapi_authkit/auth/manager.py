"""Authentication manager for FastAPI AuthKit."""

from datetime import datetime, timedelta
from typing import Optional

from fastapi import HTTPException, status
from sqlmodel import Session, select

from ..core.config import AuthConfig
from ..core.security import SecurityManager
from ..models.user import User, UserCreate, UserRead


class AuthManager:
    """Main authentication manager for FastAPI AuthKit."""
    
    def __init__(self, config: AuthConfig, session: Session):
        self.config = config
        self.session = session
        self.security = SecurityManager(config)
    
    async def register_user(self, user_create: UserCreate) -> UserRead:
        """Register a new user."""
        # Check if user already exists
        existing_user = self.session.exec(
            select(User).where(User.email == user_create.email)
        ).first()
        
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Check username if provided
        if user_create.username:
            existing_username = self.session.exec(
                select(User).where(User.username == user_create.username)
            ).first()
            
            if existing_username:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Username already taken"
                )
        
        # Create new user
        hashed_password = self.security.get_password_hash(user_create.password)
        db_user = User(
            email=user_create.email,
            username=user_create.username,
            first_name=user_create.first_name,
            last_name=user_create.last_name,
            hashed_password=hashed_password,
            is_active=user_create.is_active,
            is_superuser=user_create.is_superuser,
            is_verified=user_create.is_verified,
        )
        
        self.session.add(db_user)
        self.session.commit()
        self.session.refresh(db_user)
        
        return UserRead.model_validate(db_user)
    
    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        """Authenticate a user with email and password."""
        user = self.session.exec(
            select(User).where(User.email == email)
        ).first()
        
        if not user:
            return None
        
        if not self.security.verify_password(password, user.hashed_password):
            return None
        
        # Update last login
        user.last_login = datetime.utcnow()
        self.session.add(user)
        self.session.commit()
        
        return user
    
    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """Get user by ID."""
        return self.session.get(User, user_id)
    
    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        return self.session.exec(
            select(User).where(User.email == email)
        ).first()
    
    def create_access_token(self, user: User) -> str:
        """Create access token for user."""
        data = {"sub": str(user.id), "email": user.email}
        return self.security.create_access_token(data)
    
    def create_refresh_token(self, user: User) -> str:
        """Create refresh token for user."""
        data = {"sub": str(user.id), "email": user.email}
        return self.security.create_refresh_token(data)