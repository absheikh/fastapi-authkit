# FastAPI AuthKit 🔐

> **A comprehensive authentication and authorization toolkit for FastAPI applications**

FastAPI AuthKit makes it incredibly easy to add secure authentication, JWT tokens, role-based access control, social logins, and more to your FastAPI applications. Built with modern async patterns, SQLModel, and security-first principles.

## ✨ Features

- 🚀 **Easy Integration** - Add authentication to your FastAPI app in minutes
- 🔐 **JWT Tokens** - Secure access and refresh token management
- 👥 **User Management** - Registration, login, password reset flows
- 🛡️ **Role-Based Access Control** - Fine-grained permissions system
- 🌐 **Social Authentication** - Google, GitHub, and more (coming soon)
- 📱 **Two-Factor Authentication** - TOTP support (coming soon)
- 🎯 **Modern Async** - Built for FastAPI with full async support
- 🗃️ **SQLModel Integration** - Type-safe database operations
- 🧪 **Fully Tested** - Comprehensive test suite
- 📚 **Well Documented** - Complete API documentation

## 🚀 Quick Start

### Installation

```bash
# Create virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate

# Install FastAPI AuthKit
pip install fastapi-authkit

# 🚀 FASTEST WAY: Use the CLI to create a ready-to-run project
authkit init my-app --template basic --dev
```

> **💡 Recommended:** Use `authkit init` to create a new project with authentication pre-configured. See the [CLI Tool section](#🛠️-cli-tool---authkit) below for details.

### Manual Integration

```python
from fastapi import FastAPI, Depends
from fastapi_authkit import AuthManager, AuthConfig
from fastapi_authkit.models import UserCreate, UserRead
from fastapi_authkit.auth.dependencies import get_current_user

app = FastAPI()

# Configure authentication
config = AuthConfig()
auth = AuthManager(config)

@app.post("/register", response_model=UserRead)
async def register(user_data: UserCreate):
    return await auth.register_user(user_data)

@app.get("/protected")
async def protected_route(user = Depends(get_current_user)):
    return {"message": f"Hello {user.email}!"}
```

## 🛠️ CLI Tool - AuthKit

FastAPI AuthKit includes a powerful CLI tool for rapid project scaffolding and OAuth setup.

### Installation & Usage

```bash
# Install FastAPI AuthKit with CLI
pip install fastapi-authkit

# Check available commands
authkit --help
```

### Creating New Projects

**Basic FastAPI + Auth Project:**
```bash
# Create a new project with authentication pre-wired
authkit init my-awesome-app

# With specific template
authkit init my-app --template basic

# Database-enabled project with SQLModel
authkit init my-db-app --template database

# Create in specific directory
authkit init my-app --output ./projects/

# Auto-start development server after creation
authkit init my-app --dev
```

**Available Templates:**
- `basic` - FastAPI with JWT authentication, user registration/login
- `database` - Includes SQLModel, Alembic migrations, database auth manager

### Adding OAuth Providers

Add social authentication to existing AuthKit projects:

```bash
# Add Google OAuth
authkit add oauth google --project ./my-app

# Add GitHub OAuth  
authkit add oauth github --project ./my-app

# Add with credentials (optional)
authkit add oauth google \
  --project ./my-app \
  --client-id your_google_client_id \
  --client-secret your_google_client_secret
```

### CLI Commands Reference

| Command | Description |
|---------|-------------|
| `authkit version` | Show FastAPI AuthKit version |
| `authkit templates` | List available project templates |
| `authkit init <name>` | Create new FastAPI project with auth |
| `authkit add oauth <provider>` | Add OAuth provider to existing project |

### Generated Project Structure

When you run `authkit init my-app`, you get a complete FastAPI project:

```
my-app/
├── app.py              # FastAPI app with authentication routes
├── requirements.txt    # All dependencies included
├── pyproject.toml     # Python project configuration
├── Makefile           # Development shortcuts
├── README.md          # Project documentation
├── .env.example       # Environment variables template
├── .gitignore         # Git ignore rules
└── tests/
    ├── __init__.py
    └── test_app.py     # Ready-to-run tests
```

**Ready-to-use features:**
- ✅ User registration and login endpoints
- ✅ JWT token authentication
- ✅ Password hashing with bcrypt
- ✅ Input validation with Pydantic
- ✅ Database models (SQLModel for `database` template)
- ✅ Test suite with pytest
- ✅ Development server setup
- ✅ Environment configuration

### Example Workflow

```bash
# 1. Create a new project
authkit init my-startup --template database --dev

# 2. Add Google OAuth (opens browser for setup)
cd my-startup
authkit add oauth google

# 3. Configure your OAuth credentials in .env
# GOOGLE_CLIENT_ID=your_client_id
# GOOGLE_CLIENT_SECRET=your_client_secret

# 4. Your app now has JWT auth + Google OAuth ready!
```

### Development Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/fastapi-authkit/fastapi-authkit.git
   cd fastapi-authkit
   ```

2. **Set up development environment**
   ```bash
   # Create and activate virtual environment
   make venv
   
   # Windows
   venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   
   # Install dependencies
   make install
   ```

3. **Initialize database**
   ```bash
   make db-init
   ```

4. **Start development server**
   ```bash
   make dev
   ```

The API will be available at `http://localhost:8000` with interactive docs at `http://localhost:8000/docs`.

## 📖 API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Register a new user |
| POST | `/auth/token` | Login and get access token |
| GET | `/auth/me` | Get current user information |
| POST | `/auth/refresh` | Refresh access token (coming soon) |
| POST | `/auth/logout` | Logout and invalidate token (coming soon) |

### Example Requests

**Register a new user:**
```bash
curl -X POST "http://localhost:8000/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "securepassword123",
    "username": "johndoe",
    "first_name": "John",
    "last_name": "Doe"
  }'
```

**Login:**
```bash
curl -X POST "http://localhost:8000/auth/token" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=user@example.com&password=securepassword123"
```

**Access protected route:**
```bash
curl -X GET "http://localhost:8000/protected" \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

## 🛠️ Development Commands

| Command | Description |
|---------|-------------|
| `make dev` | Start development server with auto-reload |
| `make test` | Run all tests |
| `make test-cov` | Run tests with coverage report |
| `make lint` | Run code linting (ruff + mypy) |
| `make format` | Format code (black + isort) |
| `make db-init` | Initialize database |
| `make db-reset` | Reset database (delete and recreate) |
| `make cli-test` | Test CLI commands |
| `make docs` | Build documentation |
| `make clean` | Clean build artifacts |

## 🔧 Configuration

FastAPI AuthKit uses Pydantic settings for configuration. You can configure it via environment variables or `.env` file:

```bash
# Database
DATABASE_URL="sqlite:///./authkit.db"

# JWT Settings
SECRET_KEY="your-secret-key"
ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=30

# Password Security
PASSWORD_MIN_LENGTH=8
PASSWORD_REQUIRE_UPPERCASE=true
PASSWORD_REQUIRE_LOWERCASE=true
PASSWORD_REQUIRE_NUMBERS=true
PASSWORD_REQUIRE_SPECIAL=false

# Email (for password reset)
SMTP_SERVER="smtp.gmail.com"
SMTP_PORT=587
SMTP_USERNAME="your-email@gmail.com"
SMTP_PASSWORD="your-app-password"
FROM_EMAIL="noreply@yourapp.com"
```

## 🏗️ Project Structure

```
fastapi-authkit/
├── fastapi_authkit/          # Main package
│   ├── auth/                 # Authentication logic
│   │   ├── manager.py        # AuthManager class
│   │   └── dependencies.py   # FastAPI dependencies
│   ├── core/                 # Core utilities
│   │   ├── config.py         # Configuration
│   │   └── security.py       # Security utilities
│   ├── models/               # Database models
│   │   ├── user.py          # User model
│   │   └── token.py         # Token models
│   └── cli/                 # CLI tools
│       └── main.py          # CLI application
├── tests/                   # Test suite
├── examples/               # Example applications
├── docs/                  # Documentation
├── app.py                # Example FastAPI app
├── pyproject.toml       # Project configuration
├── Makefile            # Development commands
└── README.md          # This file
```

## 🧪 Testing

Run the test suite:

```bash
# Run all tests
make test

# Run with coverage
make test-cov

# Run specific tests
pytest tests/test_auth.py -v

# Run tests in watch mode
pytest-watch
```

## 📚 Documentation

- **API Documentation**: Available at `/docs` when running the server
- **OpenAPI Schema**: Available at `/openapi.json`
- **Full Documentation**: [Coming soon]

## 🗺️ Roadmap

### Phase 1: Core Authentication ✅
- [x] User registration and login
- [x] JWT access tokens
- [x] Password hashing with bcrypt
- [x] Protected route dependencies

### Phase 2: Enhanced Security 🚧
- [ ] Refresh token rotation
- [ ] Password reset flow
- [ ] Email verification
- [ ] Rate limiting
- [ ] Account lockout

### Phase 3: Advanced Features 📋
- [ ] Role-based access control (RBAC)
- [ ] Two-factor authentication (TOTP)
- [ ] Social authentication (Google, GitHub, etc.)
- [ ] OAuth2 server capabilities
- [ ] API key authentication

### Phase 4: Developer Experience 📋
- [ ] CLI scaffolding tool (`authkit init`)
- [ ] Database migrations
- [ ] Admin interface
- [ ] Monitoring and logging
- [ ] Performance optimizations

## 🤝 Contributing

We welcome contributions! Please see our [Contributing Guide](CONTRIBUTING.md) for details.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- [FastAPI](https://fastapi.tiangolo.com/) - The amazing web framework
- [SQLModel](https://sqlmodel.tiangolo.com/) - SQL databases in Python with type safety
- [Pydantic](https://pydantic-docs.helpmanual.io/) - Data validation using Python type hints
- [python-jose](https://github.com/mpdavis/python-jose) - JWT implementation

## 💬 Community

- 📫 **Issues**: [GitHub Issues](https://github.com/fastapi-authkit/fastapi-authkit/issues)
- 💬 **Discussions**: [GitHub Discussions](https://github.com/fastapi-authkit/fastapi-authkit/discussions)
- 🐦 **Twitter**: [@FastAPIAuthKit](https://twitter.com/FastAPIAuthKit)

---

**FastAPI AuthKit** - Making authentication simple, secure, and scalable for FastAPI applications.