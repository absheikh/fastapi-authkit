# FastAPI AuthKit - Development Makefile

.PHONY: install dev test lint format clean build docs help

# Default target
.DEFAULT_GOAL := help

# Variables
PYTHON := python
PIP := pip
VENV := venv
UVICORN := uvicorn

# Colors for output
RED := \033[0;31m
GREEN := \033[0;32m
YELLOW := \033[0;33m
BLUE := \033[0;34m
NC := \033[0m # No Color

help: ## Show this help message
	@echo "$(BLUE)FastAPI AuthKit - Development Commands$(NC)"
	@echo ""
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "$(GREEN)%-20s$(NC) %s\n", $$1, $$2}'

# Environment Setup
venv: ## Create virtual environment
	@echo "$(YELLOW)Creating virtual environment...$(NC)"
	$(PYTHON) -m venv $(VENV)
	@echo "$(GREEN)Virtual environment created!$(NC)"
	@echo "$(BLUE)To activate: $(VENV)\Scripts\activate (Windows) or source $(VENV)/bin/activate (Linux/Mac)$(NC)"

install: ## Install dependencies
	@echo "$(YELLOW)Installing dependencies...$(NC)"
	$(PIP) install -e ".[dev]"
	@echo "$(GREEN)Dependencies installed!$(NC)"

install-prod: ## Install production dependencies only
	@echo "$(YELLOW)Installing production dependencies...$(NC)"
	$(PIP) install -e .
	@echo "$(GREEN)Production dependencies installed!$(NC)"

# Development
dev: ## Run development server with auto-reload
	@echo "$(YELLOW)Starting development server...$(NC)"
	$(UVICORN) app:app --reload --host 0.0.0.0 --port 8000

dev-debug: ## Run development server with debug mode
	@echo "$(YELLOW)Starting development server in debug mode...$(NC)"
	$(UVICORN) app:app --reload --host 0.0.0.0 --port 8000 --log-level debug

# Testing
test: ## Run all tests
	@echo "$(YELLOW)Running tests...$(NC)"
	pytest

test-cov: ## Run tests with coverage
	@echo "$(YELLOW)Running tests with coverage...$(NC)"
	pytest --cov=fastapi_authkit --cov-report=term-missing --cov-report=html

test-watch: ## Run tests in watch mode
	@echo "$(YELLOW)Running tests in watch mode...$(NC)"
	pytest-watch

# Code Quality
lint: ## Run linting (ruff + mypy)
	@echo "$(YELLOW)Running linting...$(NC)"
	ruff check .
	mypy fastapi_authkit

format: ## Format code (black + isort)
	@echo "$(YELLOW)Formatting code...$(NC)"
	black .
	isort .

format-check: ## Check code formatting
	@echo "$(YELLOW)Checking code formatting...$(NC)"
	black --check .
	isort --check-only .

# Build
build: ## Build package
	@echo "$(YELLOW)Building package...$(NC)"
	$(PYTHON) -m build

clean: ## Clean build artifacts
	@echo "$(YELLOW)Cleaning build artifacts...$(NC)"
	rm -rf build/
	rm -rf dist/
	rm -rf *.egg-info/
	rm -rf .pytest_cache/
	rm -rf htmlcov/
	find . -type d -name __pycache__ -delete
	find . -type f -name "*.pyc" -delete

# Documentation
docs: ## Build documentation
	@echo "$(YELLOW)Building documentation...$(NC)"
	mkdocs build

docs-serve: ## Serve documentation locally
	@echo "$(YELLOW)Serving documentation at http://127.0.0.1:8000...$(NC)"
	mkdocs serve

# Database
db-init: ## Initialize database
	@echo "$(YELLOW)Initializing database...$(NC)"
	$(PYTHON) -c "from app import create_db_and_tables; create_db_and_tables()"
	@echo "$(GREEN)Database initialized!$(NC)"

db-reset: ## Reset database (delete and recreate)
	@echo "$(YELLOW)Resetting database...$(NC)"
	rm -f authkit.db
	$(PYTHON) -c "from app import create_db_and_tables; create_db_and_tables()"
	@echo "$(GREEN)Database reset!$(NC)"

# CLI
cli-test: ## Test CLI commands
	@echo "$(YELLOW)Testing CLI...$(NC)"
	authkit --help
	authkit version

# Pre-commit
pre-commit: format lint test ## Run pre-commit checks (format, lint, test)

# CI/CD
ci: format-check lint test ## Run CI pipeline locally

# Security
security-check: ## Run security checks
	@echo "$(YELLOW)Running security checks...$(NC)"
	safety check
	bandit -r fastapi_authkit/

# Setup shortcuts
setup: venv install ## Complete setup (venv + install)
	@echo "$(GREEN)Setup complete!$(NC)"
	@echo "$(BLUE)Run 'make dev' to start the development server$(NC)"

quick-start: install db-init ## Quick start for existing environment
	@echo "$(GREEN)Quick start complete!$(NC)"
	@echo "$(BLUE)Run 'make dev' to start the development server$(NC)"