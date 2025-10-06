"""
Main FastAPI application for testing FastAPI AuthKit.

This is an example application demonstrating how to use FastAPI AuthKit.
"""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlmodel import SQLModel, Session, create_engine, select

from fastapi_authkit.core.config import AuthConfig
from fastapi_authkit.models.user import User, UserCreate, UserRead
from fastapi_authkit.auth.manager import AuthManager
from fastapi_authkit.auth.dependencies import get_current_user

# Configuration
config = AuthConfig()

# Database setup
engine = create_engine(
    config.database_url,
    connect_args={"check_same_thread": False} if "sqlite" in config.database_url else {},
)


def create_db_and_tables():
    """Create database tables."""
    SQLModel.metadata.create_all(engine)


def get_session():
    """Get database session."""
    with Session(engine) as session:
        yield session


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    # Startup
    create_db_and_tables()
    yield
    # Shutdown


# FastAPI app
app = FastAPI(
    title="FastAPI AuthKit Example",
    description="Example application using FastAPI AuthKit for authentication",
    version="0.1.0",
    lifespan=lifespan,
)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


class Token(BaseModel):
    """Token response model."""
    access_token: str
    token_type: str
    expires_in: int


class UserRegistration(BaseModel):
    """User registration response."""
    user: UserRead
    message: str


@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "FastAPI AuthKit Example API", "version": "0.1.0"}


@app.post("/auth/register", response_model=UserRegistration)
async def register(
    user_create: UserCreate,
    session: Session = Depends(get_session),
):
    """Register a new user."""
    auth_manager = AuthManager(config, session)
    user = await auth_manager.register_user(user_create)
    
    return UserRegistration(
        user=user,
        message="User registered successfully"
    )


@app.post("/auth/token", response_model=Token)
async def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    session: Session = Depends(get_session),
):
    """Login and get access token."""
    auth_manager = AuthManager(config, session)
    user = await auth_manager.authenticate_user(form_data.username, form_data.password)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = auth_manager.create_access_token(user)
    
    return Token(
        access_token=access_token,
        token_type="bearer",
        expires_in=config.access_token_expire_minutes * 60,
    )


@app.get("/auth/me", response_model=UserRead)
async def get_current_user_info(
    session: Session = Depends(get_session),
    token: str = Depends(oauth2_scheme),
):
    """Get current user information."""
    # This is a simplified version - in production, use the dependency injection
    from fastapi_authkit.core.security import SecurityManager
    
    security_manager = SecurityManager(config)
    payload = security_manager.verify_token(token)
    
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )
    
    user = session.get(User, int(user_id))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    
    return UserRead.model_validate(user)


@app.get("/protected")
async def protected_route(
    session: Session = Depends(get_session),
    token: str = Depends(oauth2_scheme),
):
    """A protected route that requires authentication."""
    from fastapi_authkit.core.security import SecurityManager
    
    security_manager = SecurityManager(config)
    payload = security_manager.verify_token(token)
    
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return {
        "message": "This is a protected route",
        "user_id": payload.get("sub"),
        "email": payload.get("email"),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )