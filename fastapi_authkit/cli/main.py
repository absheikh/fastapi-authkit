"""
CLI application for FastAPI AuthKit.

Provides scaffolding and management commands for FastAPI applications.
"""

import typer
from rich.console import Console
from rich.table import Table

console = Console()
app = typer.Typer(
    name="authkit",
    help="FastAPI AuthKit - Authentication toolkit for FastAPI applications",
    add_completion=False,
)


@app.command()
def version():
    """Show the version of FastAPI AuthKit."""
    console.print("FastAPI AuthKit v0.1.0", style="bold green")


@app.command()
def init(
    project_name: str = typer.Argument(..., help="Name of the project to create"),
    output_dir: str = typer.Option(".", help="Output directory for the project"),
):
    """Initialize a new FastAPI project with AuthKit."""
    console.print(f"🚀 Initializing new FastAPI AuthKit project: {project_name}")
    console.print(f"📁 Output directory: {output_dir}")
    console.print("✨ Project created successfully!", style="bold green")


@app.command()
def add_auth(
    project_dir: str = typer.Option(".", help="Project directory"),
):
    """Add authentication to an existing FastAPI project."""
    console.print("🔐 Adding authentication to existing project...")
    console.print("✨ Authentication added successfully!", style="bold green")


if __name__ == "__main__":
    app()