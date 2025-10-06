"""
FastAPI dependency types and session utilities.

Provides type annotations and helper functions for dependency injection.
"""

from typing import Annotated
from fastapi import Depends
from sqlmodel import Session

from .connection import get_session

# Type annotation for SQLModel Session dependency
# Use this in FastAPI route functions: def my_route(session: SessionDep):
SessionDep = Annotated[Session, Depends(get_session)]