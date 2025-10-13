"""
CLI command implementations for FastAPI AuthKit.

This module contains the core functionality for authkit CLI commands.
"""

import os
import shutil
import sys
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.prompt import Confirm

from .templates import get_template, TEMPLATE_REGISTRY

console = Console()


def init_project(
    name: str,
    template: str = "basic",
    output_dir: str = ".",
    force: bool = False
) -> Path:
    """
    Initialize a new FastAPI AuthKit project from template.
    
    Args:
        name: Project name
        template: Template name to use
        output_dir: Directory to create project in
        force: Overwrite existing directory if it exists
        
    Returns:
        Path to created project directory
        
    Raises:
        FileExistsError: If project directory exists and force=False
        ValueError: If template is not found
    """
    if template not in TEMPLATE_REGISTRY:
        raise ValueError(f"Template '{template}' not found")
    
    # Create project directory path
    output_path = Path(output_dir).resolve()
    project_path = output_path / name
    
    # Check if directory exists
    if project_path.exists():
        if not force:
            raise FileExistsError(
                f"Directory '{project_path}' already exists. Use --force to overwrite."
            )
        console.print(f"[yellow]⚠️  Removing existing directory: {project_path}[/yellow]")
        shutil.rmtree(project_path)
    
    # Create project directory
    project_path.mkdir(parents=True, exist_ok=True)
    
    # Get template and copy files
    template_data = get_template(template)
    
    console.print(f"[blue]📋 Creating project from '{template}' template...[/blue]")
    
    # Copy template files
    _copy_template_files(template_data, project_path, name)
    
    # Process template variables
    _process_template_variables(project_path, name, template_data)
    
    return project_path


def add_oauth_provider(
    project_dir: str,
    provider: str,
    client_id: Optional[str] = None,
    client_secret: Optional[str] = None
) -> None:
    """
    Add OAuth provider configuration to existing project.
    
    Args:
        project_dir: Path to project directory
        provider: OAuth provider name ('google' or 'github')
        client_id: OAuth client ID (optional)
        client_secret: OAuth client secret (optional)
    """
    project_path = Path(project_dir).resolve()
    
    # Validate project directory
    if not project_path.exists():
        raise FileNotFoundError(f"Project directory '{project_path}' not found")
    
    # Check if it's a FastAPI AuthKit project
    app_file = project_path / "app.py"
    main_file = project_path / "main.py" 
    
    if not (app_file.exists() or main_file.exists()):
        console.print("[yellow]⚠️  This doesn't appear to be a FastAPI project[/yellow]")
        if not Confirm.ask("Continue anyway?"):
            return
    
    console.print(f"[blue]🔧 Configuring {provider.title()} OAuth provider...[/blue]")
    
    # Add OAuth provider configuration
    _add_oauth_config(project_path, provider, client_id, client_secret)
    
    # Update app code if needed
    _update_app_for_oauth(project_path, provider)


def _copy_template_files(template_data: dict, project_path: Path, project_name: str) -> None:
    """Copy template files to project directory."""
    for file_path, content in template_data["files"].items():
        target_file = project_path / file_path
        target_file.parent.mkdir(parents=True, exist_ok=True)
        
        # Replace template variables in content
        processed_content = content.replace("{{project_name}}", project_name)
        processed_content = processed_content.replace("{{PROJECT_NAME}}", project_name.upper())
        processed_content = processed_content.replace("{{Project_Name}}", project_name.title())
        
        target_file.write_text(processed_content, encoding="utf-8")
        console.print(f"  ✓ {file_path}")


def _process_template_variables(project_path: Path, project_name: str, template_data: dict) -> None:
    """Process any additional template variables or setup."""
    # Create .gitignore if not exists
    gitignore_path = project_path / ".gitignore"
    if not gitignore_path.exists():
        gitignore_content = """
# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
venv/
env/
ENV/

# FastAPI AuthKit
*.db
.env
.env.local

# IDE
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db

# Coverage
htmlcov/
.coverage
coverage.xml

# Pytest
.pytest_cache/
        """.strip()
        gitignore_path.write_text(gitignore_content)
        console.print("  ✓ .gitignore")


def _add_oauth_config(
    project_path: Path, 
    provider: str, 
    client_id: Optional[str] = None,
    client_secret: Optional[str] = None
) -> None:
    """Add OAuth provider configuration to project."""
    env_file = project_path / ".env"
    env_example_file = project_path / ".env.example"
    
    # OAuth configuration templates
    oauth_configs = {
        "google": {
            "vars": [
                f"GOOGLE_CLIENT_ID={client_id or 'your_google_client_id'}",
                f"GOOGLE_CLIENT_SECRET={client_secret or 'your_google_client_secret'}",
                "GOOGLE_REDIRECT_URI=http://localhost:8000/auth/oauth/google/callback"
            ],
            "comments": [
                "# Google OAuth Configuration",
                "# Get credentials from: https://console.cloud.google.com/"
            ]
        },
        "github": {
            "vars": [
                f"GITHUB_CLIENT_ID={client_id or 'your_github_client_id'}",
                f"GITHUB_CLIENT_SECRET={client_secret or 'your_github_client_secret'}",
                "GITHUB_REDIRECT_URI=http://localhost:8000/auth/oauth/github/callback"
            ],
            "comments": [
                "# GitHub OAuth Configuration", 
                "# Get credentials from: https://github.com/settings/developers"
            ]
        }
    }
    
    if provider not in oauth_configs:
        raise ValueError(f"Unsupported OAuth provider: {provider}")
    
    config = oauth_configs[provider]
    
    # Add to .env.example (always safe to add)
    env_content = []
    if env_example_file.exists():
        env_content = env_example_file.read_text().splitlines()
    
    # Add OAuth config if not already present
    oauth_marker = f"# {provider.title()} OAuth Configuration"
    if oauth_marker not in env_content:
        if env_content and not env_content[-1].strip() == "":
            env_content.append("")  # Add blank line
        
        env_content.extend(config["comments"])
        env_content.extend(config["vars"])
        env_content.append("")  # Add blank line after
        
        env_example_file.write_text("\n".join(env_content))
        console.print(f"  ✓ Updated .env.example with {provider} OAuth config")
    
    # Add to .env if it exists and user confirms
    if env_file.exists():
        if Confirm.ask(f"Add {provider} OAuth config to .env file?"):
            env_content = env_file.read_text().splitlines()
            
            if oauth_marker not in env_content:
                if env_content and not env_content[-1].strip() == "":
                    env_content.append("")
                
                env_content.extend(config["comments"])
                env_content.extend(config["vars"])
                env_content.append("")
                
                env_file.write_text("\n".join(env_content))
                console.print(f"  ✓ Updated .env with {provider} OAuth config")
    else:
        # Create .env file
        if Confirm.ask("Create .env file with OAuth configuration?"):
            env_content = ["# FastAPI AuthKit Configuration", ""]
            env_content.extend(config["comments"])
            env_content.extend(config["vars"])
            
            env_file.write_text("\n".join(env_content))
            console.print(f"  ✓ Created .env with {provider} OAuth config")


def _update_app_for_oauth(project_path: Path, provider: str) -> None:
    """Update app.py to include OAuth provider if needed."""
    # Look for main app file
    app_files = ["app.py", "main.py", "app/main.py"]
    app_file = None
    
    for filename in app_files:
        potential_file = project_path / filename
        if potential_file.exists():
            app_file = potential_file
            break
    
    if not app_file:
        console.print("[yellow]⚠️  No main app file found. OAuth setup skipped.[/yellow]")
        console.print("Add OAuth configuration manually to your FastAPI app.")
        return
    
    # Read app file content
    app_content = app_file.read_text()
    
    # Check if OAuth is already configured
    if f"oauth_{provider}" in app_content or f"{provider.upper()}_CLIENT_ID" in app_content:
        console.print(f"  ℹ️  {provider.title()} OAuth appears already configured")
        return
    
    console.print(f"  ℹ️  OAuth configuration added to environment variables")
    console.print(f"  ℹ️  Manual app.py updates may be needed for {provider} OAuth")
    
    # TODO: Could add automatic code injection here for more advanced setups