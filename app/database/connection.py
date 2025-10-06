"""
Database connection and session management for FastAPI AuthKit.

This module provides:
- SQLite database connection with SQLModel
- Session factory and dependency injection
- Database initialization functions
"""

import os
from pathlib import Path
from sqlmodel import SQLModel, create_engine, Session

# Database configuration
DATABASE_URL = "sqlite:///./dev.db"

# Create engine with SQLite-specific options
engine = create_engine(
    DATABASE_URL,
    echo=True,  # Enable SQL logging for development
    connect_args={"check_same_thread": False}  # Required for SQLite with FastAPI
)


def create_db_and_tables():
    """
    Create all database tables.
    
    This function creates all SQLModel tables in the database.
    Used for development without migrations.
    """
    SQLModel.metadata.create_all(engine)


def get_session():
    """
    Generator function to provide database sessions.
    
    Yields a SQLModel Session instance and ensures it's closed after use.
    Used as a FastAPI dependency.
    """
    with Session(engine) as session:
        yield session


def init_database():
    """
    Initialize the database on application startup.
    
    Creates tables and performs any necessary setup.
    """
    print("🗄️  Initializing database...")
    
    # Create database directory if it doesn't exist
    db_file = Path("./dev.db")
    if not db_file.parent.exists():
        db_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Create all tables
    create_db_and_tables()
    
    print(f"✅ Database initialized: {DATABASE_URL}")
    
    # Check if database file exists and show info
    if db_file.exists():
        size = db_file.stat().st_size
        print(f"📊 Database file size: {size} bytes")


def reset_database():
    """
    Reset the database by dropping and recreating all tables.
    
    ⚠️ WARNING: This will delete all data! Only use in development.
    """
    print("🔄 Resetting database...")
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    print("✅ Database reset complete")