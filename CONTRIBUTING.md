# Contributing to FastAPI AuthKit

Thank you for your interest in contributing to FastAPI AuthKit! This document provides guidelines and instructions for contributing.

## 🚀 Getting Started

1. Fork the repository on GitHub
2. Clone your fork locally
3. Set up the development environment
4. Make your changes
5. Submit a pull request

## 📋 Development Setup

```bash
# Clone your fork
git clone https://github.com/your-username/fastapi-authkit.git
cd fastapi-authkit

# Create virtual environment
make venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install development dependencies
make install

# Initialize database
make db-init

# Run tests to ensure everything works
make test
```

## 🧪 Running Tests

Always run tests before submitting a pull request:

```bash
# Run all tests
make test

# Run tests with coverage
make test-cov

# Run specific tests
pytest tests/test_auth.py -v
```

## 📝 Code Style

We use several tools to maintain code quality:

```bash
# Format code
make format

# Check linting
make lint

# Run pre-commit checks
make pre-commit
```

## 🎯 Pull Request Process

1. Ensure your code follows our style guidelines
2. Add tests for any new functionality
3. Update documentation if needed
4. Ensure all tests pass
5. Submit a pull request with a clear description

## 📧 Contact

- GitHub Issues: For bugs and feature requests
- GitHub Discussions: For questions and general discussion