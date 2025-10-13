"""
Project templates for FastAPI AuthKit CLI.

This module contains template definitions and content for generating new projects.
"""

import os
from typing import Dict, Any


# Template registry
TEMPLATE_REGISTRY: Dict[str, Dict[str, Any]] = {}


def register_template(name: str, description: str, features: list, files: dict):
    """Register a new project template."""
    TEMPLATE_REGISTRY[name] = {
        "description": description,
        "features": features,
        "files": files
    }


def get_template(name: str) -> Dict[str, Any]:
    """Get template data by name."""
    if name not in TEMPLATE_REGISTRY:
        raise ValueError(f"Template '{name}' not found")
    return TEMPLATE_REGISTRY[name]


# Basic template with minimal authentication
BASIC_TEMPLATE_FILES = {
    "app.py": '''#!/usr/bin/env python3
"""
{{project_name}} - FastAPI application with AuthKit.

A FastAPI application with built-in authentication using FastAPI AuthKit.
"""

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware

from fastapi_authkit.auth import SimpleAuthManager, AuthConfig
from fastapi_authkit.core.dependencies import CurrentUser

# Initialize authentication
config = AuthConfig()
auth_manager = SimpleAuthManager(config)

# Create FastAPI app
app = FastAPI(
    title="{{Project_Name}}",
    description="FastAPI application with AuthKit authentication",
    version="0.1.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Add your frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Welcome endpoint."""
    return {
        "message": "Welcome to {{Project_Name}}!",
        "docs": "/docs",
        "auth": {
            "register": "/auth/register", 
            "login": "/auth/token",
            "profile": "/auth/me"
        }
    }


@app.post("/auth/register")
async def register(username: str, password: str):
    """Register a new user."""
    user = auth_manager.create_user(username, password)
    return {"message": f"User {user.username} registered successfully"}


@app.post("/auth/token")
async def login(username: str, password: str):
    """Login and get access token."""
    token = auth_manager.create_access_token(username, password)
    if not token:
        return {"error": "Invalid credentials"}
    return {"access_token": token, "token_type": "bearer"}


@app.get("/auth/me")
async def get_current_user(current_user: CurrentUser):
    """Get current user information."""
    return {
        "username": current_user.username,
        "active": current_user.is_active
    }


@app.get("/protected")
async def protected_endpoint(current_user: CurrentUser):
    """Example protected endpoint."""
    return {
        "message": f"Hello {current_user.username}!",
        "data": "This is protected content"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
''',

    "requirements.txt": '''fastapi>=0.104.0
fastapi-authkit>=0.1.0
uvicorn[standard]>=0.24.0
python-multipart>=0.0.6
''',

    "pyproject.toml": '''[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "{{project_name}}"
version = "0.1.0"
description = "FastAPI application with AuthKit authentication"
dependencies = [
    "fastapi>=0.104.0",
    "fastapi-authkit>=0.1.0", 
    "uvicorn[standard]>=0.24.0",
    "python-multipart>=0.0.6",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "pytest-asyncio>=0.21.0",
    "httpx>=0.25.0",
]
''',

    ".env.example": '''# FastAPI AuthKit Configuration
SECRET_KEY=your-secret-key-here
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Application Configuration  
DEBUG=True
HOST=127.0.0.1
PORT=8000
''',

    "Makefile": '''# {{Project_Name}} Makefile

.PHONY: help install dev test run clean

help: ## Show this help message
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \\033[36m%-15s\\033[0m %s\\n", $$1, $$2}'

install: ## Install dependencies
	pip install -e .

dev: ## Set up development environment
	python -m venv venv
	venv\\Scripts\\activate && pip install -e .[dev]
	@echo "Development environment ready!"
	@echo "Activate with: venv\\Scripts\\activate"

test: ## Run tests
	pytest

run: ## Run the development server
	python app.py

clean: ## Clean up build artifacts
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
''',

    "README.md": '''# {{Project_Name}}

A FastAPI application with built-in authentication using FastAPI AuthKit.

## Features

- 🔐 User registration and authentication
- 🛡️ JWT token-based security
- 📚 Automatic API documentation
- 🚀 Fast and modern async framework

## Quick Start

### 1. Set up environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\\Scripts\\activate  # Windows
# or
source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -e .
```

### 2. Configure environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your configuration
# At minimum, set a secure SECRET_KEY
```

### 3. Run the application

```bash
# Start development server
python app.py

# Or use the Makefile
make run
```

### 4. Test the API

Visit [http://localhost:8000/docs](http://localhost:8000/docs) for interactive API documentation.

#### Register a user:
```bash
curl -X POST "http://localhost:8000/auth/register" \\
  -H "Content-Type: application/x-www-form-urlencoded" \\
  -d "username=testuser&password=testpass"
```

#### Login:
```bash
curl -X POST "http://localhost:8000/auth/token" \\
  -H "Content-Type: application/x-www-form-urlencoded" \\
  -d "username=testuser&password=testpass"
```

#### Access protected endpoint:
```bash
curl -X GET "http://localhost:8000/auth/me" \\
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

## Development

### Available Commands

- `make help` - Show available commands
- `make install` - Install dependencies
- `make dev` - Set up development environment
- `make test` - Run tests
- `make run` - Start development server
- `make clean` - Clean build artifacts

### Adding Features

This project is built with [FastAPI AuthKit](https://github.com/fastapi/authkit). You can easily add:

- Database integration
- OAuth providers (Google, GitHub)
- Role-based access control
- Password reset functionality

## Project Structure

```
{{project_name}}/
├── app.py              # Main FastAPI application
├── requirements.txt    # Python dependencies
├── pyproject.toml     # Project configuration
├── .env.example       # Environment template
├── Makefile          # Development commands
└── README.md         # This file
```

## License

This project is generated from FastAPI AuthKit templates.
''',

    "tests/__init__.py": '''"""Tests for {{project_name}}."""''',

    "tests/test_app.py": '''"""
Tests for {{project_name}} application.
"""

import pytest
from fastapi.testclient import TestClient

from app import app

client = TestClient(app)


def test_root():
    """Test root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "{{Project_Name}}" in data["message"]


def test_register_user():
    """Test user registration."""
    response = client.post(
        "/auth/register",
        data={"username": "testuser", "password": "testpass"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "registered successfully" in data["message"]


def test_login():
    """Test user login.""" 
    # First register a user
    client.post(
        "/auth/register",
        data={"username": "logintest", "password": "testpass"}
    )
    
    # Then login
    response = client.post(
        "/auth/token",
        data={"username": "logintest", "password": "testpass"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_protected_endpoint():
    """Test protected endpoint access."""
    # Register and login to get token
    client.post(
        "/auth/register", 
        data={"username": "protected_test", "password": "testpass"}
    )
    
    login_response = client.post(
        "/auth/token",
        data={"username": "protected_test", "password": "testpass"}
    )
    token = login_response.json()["access_token"]
    
    # Access protected endpoint
    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "protected_test"


def test_protected_endpoint_without_token():
    """Test protected endpoint without authentication."""
    response = client.get("/auth/me")
    assert response.status_code == 401
'''
}

# Database template with SQLModel integration
DATABASE_TEMPLATE_FILES = {
    "app.py": '''#!/usr/bin/env python3
"""
{{project_name}} - FastAPI application with database and authentication.

A FastAPI application with SQLModel database integration and FastAPI AuthKit authentication.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlmodel import Session

from fastapi_authkit.auth import DatabaseAuthManager, AuthConfig
from fastapi_authkit.core.dependencies import CurrentUser
from fastapi_authkit.database import init_database, get_session
from fastapi_authkit.models.user import User, UserCreate, UserResponse, TokenResponse

# Initialize authentication
config = AuthConfig()
auth_manager = DatabaseAuthManager(config)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    # Startup
    print("🚀 Starting {{Project_Name}}...")
    init_database()
    yield
    # Shutdown
    print("🔄 Shutting down {{Project_Name}}...")


# Create FastAPI app
app = FastAPI(
    title="{{Project_Name}}",
    description="FastAPI application with database and authentication",
    version="0.1.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Welcome endpoint."""
    return {
        "message": "Welcome to {{Project_Name}}!",
        "docs": "/docs",
        "auth": {
            "register": "/auth/register",
            "login": "/auth/token", 
            "profile": "/auth/me"
        }
    }


@app.post("/auth/register", response_model=UserResponse)
async def register(
    user_data: UserCreate,
    session: Session = Depends(get_session)
):
    """Register a new user."""
    # Check if user already exists
    existing_user = auth_manager.get_user_by_email(session, user_data.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    existing_user = auth_manager.get_user_by_username(session, user_data.username)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )
    
    # Create user
    user = auth_manager.create_user(session, user_data)
    return UserResponse(**user.dict())


@app.post("/auth/token", response_model=TokenResponse)
async def login(
    username: str,
    password: str,
    session: Session = Depends(get_session)
):
    """Login and get access tokens."""
    user = auth_manager.authenticate_user(session, username, password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )
    
    # Create tokens
    access_token_data = auth_manager.create_access_token(user)
    refresh_token = auth_manager.create_refresh_token(session, user)
    
    return TokenResponse(
        access_token=access_token_data["access_token"],
        refresh_token=refresh_token.jti,
        token_type="bearer",
        expires_in=access_token_data["expires_in"]
    )


@app.get("/auth/me", response_model=UserResponse)
async def get_current_user(current_user: CurrentUser):
    """Get current user information."""
    return UserResponse(**current_user.dict())


@app.get("/protected")
async def protected_endpoint(current_user: CurrentUser):
    """Example protected endpoint.""" 
    return {
        "message": f"Hello {current_user.username}!",
        "user_id": current_user.id,
        "data": "This is protected content"
    }


@app.get("/users", response_model=list[UserResponse])
async def list_users(
    current_user: CurrentUser,
    session: Session = Depends(get_session)
):
    """List all users (example endpoint)."""
    # In a real app, you might want to restrict this to admin users
    users = session.query(User).all()
    return [UserResponse(**user.dict()) for user in users]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
''',

    "requirements.txt": '''fastapi>=0.104.0
fastapi-authkit>=0.1.0
sqlmodel>=0.0.14
uvicorn[standard]>=0.24.0
python-multipart>=0.0.6
''',

    "pyproject.toml": '''[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[project]
name = "{{project_name}}"
version = "0.1.0"
description = "FastAPI application with database and authentication"
dependencies = [
    "fastapi>=0.104.0",
    "fastapi-authkit>=0.1.0",
    "sqlmodel>=0.0.14",
    "uvicorn[standard]>=0.24.0", 
    "python-multipart>=0.0.6",
]

[project.optional-dependencies]
dev = [
    "pytest>=7.0.0",
    "pytest-asyncio>=0.21.0", 
    "httpx>=0.25.0",
]
''',

    ".env.example": '''# FastAPI AuthKit Configuration
SECRET_KEY=your-secret-key-here-minimum-32-characters
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=30

# Database Configuration
DATABASE_URL=sqlite:///./{{project_name}}.db

# Application Configuration
DEBUG=True
HOST=127.0.0.1
PORT=8000
''',

    "Makefile": '''# {{Project_Name}} Makefile

.PHONY: help install dev test run clean db-init

help: ## Show this help message
	@echo "Available commands:"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \\033[36m%-15s\\033[0m %s\\n", $$1, $$2}'

install: ## Install dependencies
	pip install -e .

dev: ## Set up development environment
	python -m venv venv
	venv\\Scripts\\activate && pip install -e .[dev]
	@echo "Development environment ready!"
	@echo "Activate with: venv\\Scripts\\activate"

test: ## Run tests
	pytest

run: ## Run the development server
	python app.py

db-init: ## Initialize database
	python -c "from fastapi_authkit.database import init_database; init_database()"

clean: ## Clean up build artifacts
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf *.db
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
''',

    "README.md": '''# {{Project_Name}}

A FastAPI application with SQLModel database integration and FastAPI AuthKit authentication.

## Features

- 🔐 User registration and authentication with database storage
- 🗄️ SQLModel database integration with SQLite
- 🛡️ JWT token-based security with refresh tokens
- 📚 Automatic API documentation
- 🚀 Fast and modern async framework

## Quick Start

### 1. Set up environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment  
venv\\Scripts\\activate  # Windows
# or
source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -e .
```

### 2. Configure environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your configuration
# At minimum, set a secure SECRET_KEY (32+ characters)
```

### 3. Initialize database

```bash
# Initialize the database
make db-init

# Or manually:
python -c "from fastapi_authkit.database import init_database; init_database()"
```

### 4. Run the application

```bash
# Start development server
python app.py

# Or use the Makefile
make run
```

Visit [http://localhost:8000/docs](http://localhost:8000/docs) for interactive API documentation.

## API Usage

### Register a user:
```bash
curl -X POST "http://localhost:8000/auth/register" \\
  -H "Content-Type: application/json" \\
  -d '{
    "username": "testuser",
    "email": "test@example.com", 
    "password": "securepassword"
  }'
```

### Login:
```bash
curl -X POST "http://localhost:8000/auth/token" \\
  -H "Content-Type: application/x-www-form-urlencoded" \\
  -d "username=testuser&password=securepassword"
```

### Access protected endpoint:
```bash
curl -X GET "http://localhost:8000/auth/me" \\
  -H "Authorization: Bearer YOUR_TOKEN_HERE"
```

## Development

### Available Commands

- `make help` - Show available commands
- `make install` - Install dependencies
- `make dev` - Set up development environment
- `make test` - Run tests
- `make run` - Start development server  
- `make db-init` - Initialize database
- `make clean` - Clean build artifacts

### Database

This project uses SQLite by default. The database file will be created as `{{project_name}}.db` in the project root.

For production, you can change the `DATABASE_URL` in your `.env` file to use PostgreSQL or other supported databases.

### Adding Features

This project is built with [FastAPI AuthKit](https://github.com/fastapi/authkit). You can easily add:

- OAuth providers (Google, GitHub) with `authkit add oauth google`
- Role-based access control
- Password reset functionality
- Additional user fields and models

## Project Structure

```
{{project_name}}/
├── app.py              # Main FastAPI application
├── requirements.txt    # Python dependencies  
├── pyproject.toml     # Project configuration
├── .env.example       # Environment template
├── Makefile          # Development commands
├── {{project_name}}.db # SQLite database (created on first run)
├── tests/             # Test files
└── README.md         # This file
```

## License

This project is generated from FastAPI AuthKit templates.
''',

    "tests/__init__.py": '''"""Tests for {{project_name}}."""''',

    "tests/test_app.py": '''"""
Tests for {{project_name}} application with database.
"""

import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, SQLModel, create_engine
from sqlmodel.pool import StaticPool

from app import app
from fastapi_authkit.database import get_session


@pytest.fixture
def test_session():
    """Create test database session."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    
    with Session(engine) as session:
        yield session


@pytest.fixture 
def client(test_session):
    """Create test client with test database."""
    def get_test_session():
        return test_session
    
    app.dependency_overrides[get_session] = get_test_session
    client = TestClient(app)
    yield client
    app.dependency_overrides.clear()


def test_root(client):
    """Test root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "{{Project_Name}}" in data["message"]


def test_register_user(client):
    """Test user registration."""
    user_data = {
        "username": "testuser",
        "email": "test@example.com",
        "password": "testpassword"
    }
    
    response = client.post("/auth/register", json=user_data)
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "testuser"
    assert data["email"] == "test@example.com"
    assert "id" in data


def test_register_duplicate_user(client):
    """Test registering duplicate user fails."""
    user_data = {
        "username": "testuser",
        "email": "test@example.com", 
        "password": "testpassword"
    }
    
    # Register first user
    response1 = client.post("/auth/register", json=user_data)
    assert response1.status_code == 200
    
    # Try to register same user again
    response2 = client.post("/auth/register", json=user_data)
    assert response2.status_code == 400


def test_login(client):
    """Test user login."""
    # First register a user
    user_data = {
        "username": "logintest",
        "email": "logintest@example.com",
        "password": "testpassword"
    }
    client.post("/auth/register", json=user_data)
    
    # Then login
    response = client.post(
        "/auth/token",
        data={"username": "logintest", "password": "testpassword"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


def test_protected_endpoint(client):
    """Test protected endpoint access."""
    # Register and login to get token
    user_data = {
        "username": "protected_test",
        "email": "protected@example.com", 
        "password": "testpassword"
    }
    client.post("/auth/register", json=user_data)
    
    login_response = client.post(
        "/auth/token",
        data={"username": "protected_test", "password": "testpassword"}
    )
    token = login_response.json()["access_token"]
    
    # Access protected endpoint
    response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["username"] == "protected_test"


def test_protected_endpoint_without_token(client):
    """Test protected endpoint without authentication."""
    response = client.get("/auth/me")
    assert response.status_code == 401
'''
}

# Register templates
register_template(
    "basic",
    "Basic FastAPI app with simple in-memory authentication",
    ["JWT Authentication", "User Registration", "Protected Routes", "API Documentation"],
    BASIC_TEMPLATE_FILES
)

register_template(
    "database", 
    "FastAPI app with SQLModel database and comprehensive authentication",
    ["JWT Authentication", "SQLModel Database", "User Registration", "Refresh Tokens", "Protected Routes", "API Documentation"],
    DATABASE_TEMPLATE_FILES
)