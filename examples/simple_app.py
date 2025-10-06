"""
Simple FastAPI application with FastAPI AuthKit integration.

This example demonstrates the basic usage of FastAPI AuthKit
for adding authentication to a FastAPI application.
"""

from fastapi import Depends, FastAPI, HTTPException
from sqlmodel import Session, SQLModel, create_engine

from fastapi_authkit import AuthManager, AuthConfig
from fastapi_authkit.models import UserCreate, UserRead
from fastapi_authkit.auth.dependencies import get_current_user

# Initialize FastAPI app
app = FastAPI(
    title="FastAPI AuthKit Simple Example",
    description="A simple example showing FastAPI AuthKit integration",
    version="1.0.0",
)

# Configuration
config = AuthConfig()

# Database setup
engine = create_engine(config.database_url)
SQLModel.metadata.create_all(engine)


def get_session():
    """Get database session."""
    with Session(engine) as session:
        yield session


@app.get("/")
def read_root():
    """Root endpoint."""
    return {"message": "FastAPI AuthKit Simple Example"}


@app.post("/register", response_model=UserRead)
async def register(
    user_create: UserCreate,
    session: Session = Depends(get_session),
):
    """Register a new user."""
    auth_manager = AuthManager(config, session)
    return await auth_manager.register_user(user_create)


@app.get("/profile", response_model=UserRead)
async def get_profile(
    user = Depends(get_current_user),
):
    """Get user profile (protected route)."""
    return UserRead.model_validate(user)


@app.get("/dashboard")
async def dashboard(
    user = Depends(get_current_user),
):
    """User dashboard (protected route)."""
    return {
        "message": f"Welcome to your dashboard, {user.first_name or user.email}!",
        "user_id": user.id,
        "email": user.email,
        "is_verified": user.is_verified,
    }