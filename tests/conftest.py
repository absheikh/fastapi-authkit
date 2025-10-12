"""Test configuration and fixtures for FastAPI AuthKit."""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from fastapi_authkit.core.config import AuthConfig


@pytest.fixture(name="session")
def session_fixture():
    """Create a test database session."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def config():
    """Create test configuration."""
    return AuthConfig(
        database_url="sqlite:///:memory:",
        secret_key="test-secret-key",
        access_token_expire_minutes=30,
    )


@pytest.fixture
def client(session):
    """Create test client."""
    from app_with_db import app
    from app.database import get_session
    
    def get_session_override():
        return session
    
    app.dependency_overrides[get_session] = get_session_override
    
    with TestClient(app) as test_client:
        yield test_client
    
    app.dependency_overrides.clear()