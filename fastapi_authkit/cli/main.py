"""
CLI application for FastAPI AuthKit.

Provides scaffolding and management commands for FastAPI applications with authentication.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

from .commands import init_project, add_oauth_provider
from .templates import TEMPLATE_REGISTRY

console = Console()

# Main Typer app
app = typer.Typer(
    name="authkit",
    help="FastAPI AuthKit - Authentication toolkit for FastAPI applications",
    add_completion=False,
    rich_markup_mode="rich",
)

# Subcommand apps
add_app = typer.Typer(
    name="add",
    help="Add features to existing FastAPI AuthKit projects",
    add_completion=False,
)

# OAuth subcommand app
oauth_app = typer.Typer(
    name="oauth",
    help="Add OAuth providers to your project",
    add_completion=False,
)

# Add subcommands to main app
add_app.add_typer(oauth_app, name="oauth")
app.add_typer(add_app, name="add")


@app.command()
def version():
    """Show the version of FastAPI AuthKit."""
    console.print("[bold green]FastAPI AuthKit v0.1.0[/bold green]")
    console.print("🛡️  Authentication toolkit for FastAPI applications")


@app.command()
def templates():
    """List available project templates."""
    table = Table(title="Available Project Templates")
    table.add_column("Template", style="cyan", no_wrap=True)
    table.add_column("Description", style="white")
    table.add_column("Features", style="green")

    for template_name, template_info in TEMPLATE_REGISTRY.items():
        features = ", ".join(template_info.get("features", []))
        table.add_row(
            template_name,
            template_info.get("description", ""),
            features
        )

    console.print(table)


@app.command()
def init(
    name: str = typer.Argument(..., help="Name of the project to create"),
    template: str = typer.Option(
        "basic",
        "--template",
        "-t",
        help="Template to use for project initialization"
    ),
    output_dir: str = typer.Option(
        ".",
        "--output",
        "-o",
        help="Output directory for the project"
    ),
    dev: bool = typer.Option(
        False,
        "--dev",
        help="Run 'make dev' after project creation"
    ),
    force: bool = typer.Option(
        False,
        "--force",
        "-f",
        help="Overwrite existing directory if it exists"
    ),
):
    """
    Initialize a new FastAPI project with AuthKit.
    
    Creates a new FastAPI project pre-wired with authentication features.
    """
    console.print(Panel.fit(
        f"[bold blue]FastAPI AuthKit Project Initialization[/bold blue]\n\n"
        f"Project: [cyan]{name}[/cyan]\n"
        f"Template: [yellow]{template}[/yellow]\n"
        f"Output: [green]{output_dir}[/green]",
        title="🚀 Project Setup"
    ))

    # Validate template
    if template not in TEMPLATE_REGISTRY:
        console.print(f"[red]❌ Template '{template}' not found[/red]")
        console.print("Available templates:")
        for t in TEMPLATE_REGISTRY.keys():
            console.print(f"  • {t}")
        raise typer.Exit(1)

    try:
        project_path = init_project(
            name=name,
            template=template,
            output_dir=output_dir,
            force=force
        )
        
        console.print(f"[green]✅ Project '{name}' created successfully![/green]")
        console.print(f"📁 Location: [cyan]{project_path}[/cyan]")

        # Show next steps
        console.print(Panel.fit(
            f"[bold]Next Steps:[/bold]\n\n"
            f"1. [cyan]cd {project_path}[/cyan]\n"
            f"2. [cyan]python -m venv venv[/cyan]\n"
            f"3. [cyan]venv\\Scripts\\activate[/cyan]  # Windows\n"
            f"4. [cyan]pip install -e .[/cyan]\n"
            f"5. [cyan]python app.py[/cyan]\n\n"
            f"Or use the Makefile: [cyan]make dev[/cyan]",
            title="🎯 Getting Started"
        ))

        # Optionally run make dev
        if dev:
            if Path(project_path / "Makefile").exists():
                console.print("[yellow]Running 'make dev'...[/yellow]")
                try:
                    subprocess.run(["make", "dev"], cwd=project_path, check=True)
                    console.print("[green]✅ Development environment set up![/green]")
                except subprocess.CalledProcessError:
                    console.print("[yellow]⚠️  'make dev' failed. Run commands manually.[/yellow]")
            else:
                console.print("[yellow]⚠️  No Makefile found. Run setup commands manually.[/yellow]")

    except FileExistsError as e:
        console.print(f"[red]❌ {e}[/red]")
        console.print("Use --force to overwrite existing directory")
        raise typer.Exit(1)
    except Exception as e:
        console.print(f"[red]❌ Error creating project: {e}[/red]")
        raise typer.Exit(1)


@oauth_app.command()
def google(
    project_dir: str = typer.Option(
        ".",
        "--project",
        "-p",
        help="Project directory (default: current directory)"
    ),
    client_id: Optional[str] = typer.Option(
        None,
        "--client-id",
        help="Google OAuth client ID"
    ),
    client_secret: Optional[str] = typer.Option(
        None,
        "--client-secret",
        help="Google OAuth client secret"
    ),
):
    """Add Google OAuth provider to your FastAPI AuthKit project."""
    console.print("[bold blue]🔐 Adding Google OAuth Provider[/bold blue]")
    
    try:
        add_oauth_provider(
            project_dir=project_dir,
            provider="google",
            client_id=client_id,
            client_secret=client_secret
        )
        console.print("[green]✅ Google OAuth provider added successfully![/green]")
        
        console.print(Panel.fit(
            "[bold]Configuration Steps:[/bold]\n\n"
            "1. Get credentials from [link=https://console.cloud.google.com/]Google Cloud Console[/link]\n"
            "2. Update your [cyan].env[/cyan] file with:\n"
            "   [yellow]GOOGLE_CLIENT_ID=your_client_id[/yellow]\n"
            "   [yellow]GOOGLE_CLIENT_SECRET=your_secret[/yellow]\n"
            "3. Restart your FastAPI server\n"
            "4. Test at [cyan]/auth/oauth/google/login[/cyan]",
            title="🎯 Next Steps"
        ))
    except Exception as e:
        console.print(f"[red]❌ Error adding Google OAuth: {e}[/red]")
        raise typer.Exit(1)


@oauth_app.command()
def github(
    project_dir: str = typer.Option(
        ".",
        "--project",
        "-p",
        help="Project directory (default: current directory)"
    ),
    client_id: Optional[str] = typer.Option(
        None,
        "--client-id",
        help="GitHub OAuth client ID"
    ),
    client_secret: Optional[str] = typer.Option(
        None,
        "--client-secret",
        help="GitHub OAuth client secret"
    ),
):
    """Add GitHub OAuth provider to your FastAPI AuthKit project."""
    console.print("[bold blue]🔐 Adding GitHub OAuth Provider[/bold blue]")
    
    try:
        add_oauth_provider(
            project_dir=project_dir,
            provider="github",
            client_id=client_id,
            client_secret=client_secret
        )
        console.print("[green]✅ GitHub OAuth provider added successfully![/green]")
        
        console.print(Panel.fit(
            "[bold]Configuration Steps:[/bold]\n\n"
            "1. Get credentials from [link=https://github.com/settings/developers]GitHub Developer Settings[/link]\n"
            "2. Update your [cyan].env[/cyan] file with:\n"
            "   [yellow]GITHUB_CLIENT_ID=your_client_id[/yellow]\n"
            "   [yellow]GITHUB_CLIENT_SECRET=your_secret[/yellow]\n"
            "3. Restart your FastAPI server\n"
            "4. Test at [cyan]/auth/oauth/github/login[/cyan]",
            title="🎯 Next Steps"
        ))
    except Exception as e:
        console.print(f"[red]❌ Error adding GitHub OAuth: {e}[/red]")
        raise typer.Exit(1)


@add_app.command()
def auth(
    project_dir: str = typer.Option(
        ".",
        "--project",
        "-p", 
        help="Project directory (default: current directory)"
    ),
):
    """Add authentication features to an existing FastAPI project."""
    console.print("[bold blue]🔐 Adding Authentication Features[/bold blue]")
    console.print(f"📁 Project directory: [cyan]{project_dir}[/cyan]")
    
    # TODO: Implement adding auth to existing project
    console.print("[yellow]⚠️  This feature is coming soon![/yellow]")
    console.print("For now, use [cyan]authkit init[/cyan] to create a new project with authentication.")


def main():
    """Entry point for the CLI."""
    try:
        app()
    except KeyboardInterrupt:
        console.print("\n[yellow]Operation cancelled by user[/yellow]")
        sys.exit(1)
    except Exception as e:
        console.print(f"\n[red]Unexpected error: {e}[/red]")
        sys.exit(1)


if __name__ == "__main__":
    main()