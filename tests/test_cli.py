"""
Tests for FastAPI AuthKit CLI functionality.

These tests verify that the authkit CLI correctly generates project templates,
adds OAuth providers, and creates valid FastAPI applications.
"""

import os
import shutil
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest
from typer.testing import CliRunner

from fastapi_authkit.cli.main import app
from fastapi_authkit.cli.templates import TEMPLATE_REGISTRY
from fastapi_authkit.cli.commands import init_project, add_oauth_provider


runner = CliRunner()


@pytest.fixture
def temp_dir():
    """Create temporary directory for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def mock_project_dir(temp_dir):
    """Create a mock FastAPI project directory."""
    project_dir = temp_dir / "test_project"
    project_dir.mkdir()
    
    # Create a basic app.py
    app_file = project_dir / "app.py"
    app_file.write_text("""
from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def root():
    return {"message": "Hello World"}
    """)
    
    # Create .env.example to make it look like an AuthKit project
    env_example = project_dir / ".env.example"
    env_example.write_text("# FastAPI AuthKit Configuration\n")
    
    return project_dir


class TestCLICommands:
    """Test CLI command functionality."""
    
    def test_version_command(self):
        """Test version command."""
        result = runner.invoke(app, ["version"])
        assert result.exit_code == 0
        assert "FastAPI AuthKit v0.1.0" in result.stdout
        assert "Authentication toolkit" in result.stdout
    
    def test_templates_command(self):
        """Test templates listing command."""
        result = runner.invoke(app, ["templates"])
        assert result.exit_code == 0
        assert "Available Project Templates" in result.stdout
        assert "basic" in result.stdout
        assert "database" in result.stdout
    
    def test_init_basic_project(self, temp_dir):
        """Test creating basic project template."""
        project_name = "test_basic_app"
        
        result = runner.invoke(app, [
            "init", project_name,
            "--template", "basic",
            "--output", str(temp_dir)
        ])
        
        assert result.exit_code == 0
        assert "created successfully!" in result.stdout
        
        # Verify project structure
        project_path = temp_dir / project_name
        assert project_path.exists()
        assert (project_path / "app.py").exists()
        assert (project_path / "requirements.txt").exists()
        assert (project_path / "README.md").exists()
        assert (project_path / ".env.example").exists()
        assert (project_path / "Makefile").exists()
        assert (project_path / "tests" / "__init__.py").exists()
        assert (project_path / "tests" / "test_app.py").exists()
        
        # Verify content substitution
        app_content = (project_path / "app.py").read_text(encoding="utf-8")
        assert project_name in app_content
        assert "test_basic_app" in app_content
        
        readme_content = (project_path / "README.md").read_text(encoding="utf-8")
        assert project_name in readme_content
    
    def test_init_database_project(self, temp_dir):
        """Test creating database project template."""
        project_name = "test_db_app"
        
        result = runner.invoke(app, [
            "init", project_name,
            "--template", "database", 
            "--output", str(temp_dir)
        ])
        
        assert result.exit_code == 0
        
        # Verify database-specific files
        project_path = temp_dir / project_name
        app_content = (project_path / "app.py").read_text(encoding="utf-8")
        assert "DatabaseAuthManager" in app_content
        assert "SQLModel" in app_content
        assert "Session" in app_content
        
        requirements_content = (project_path / "requirements.txt").read_text(encoding="utf-8")
        assert "sqlmodel" in requirements_content
    
    def test_init_invalid_template(self, temp_dir):
        """Test creating project with invalid template."""
        result = runner.invoke(app, [
            "init", "test_app",
            "--template", "nonexistent",
            "--output", str(temp_dir)
        ])
        
        assert result.exit_code == 1
        assert "not found" in result.stdout
    
    def test_init_existing_directory_without_force(self, temp_dir):
        """Test creating project in existing directory without force."""
        project_name = "existing_app"
        existing_dir = temp_dir / project_name
        existing_dir.mkdir()
        
        result = runner.invoke(app, [
            "init", project_name,
            "--output", str(temp_dir)
        ])
        
        assert result.exit_code == 1
        assert "already exists" in result.stdout
    
    def test_init_existing_directory_with_force(self, temp_dir):
        """Test creating project in existing directory with force."""
        project_name = "existing_app"
        existing_dir = temp_dir / project_name
        existing_dir.mkdir()
        (existing_dir / "old_file.txt").write_text("old content")
        
        result = runner.invoke(app, [
            "init", project_name,
            "--output", str(temp_dir),
            "--force"
        ])
        
        assert result.exit_code == 0
        assert "created successfully!" in result.stdout
        
        # Verify old content is gone
        assert not (existing_dir / "old_file.txt").exists()
        assert (existing_dir / "app.py").exists()
    
    @patch('subprocess.run')
    def test_init_with_dev_flag(self, mock_subprocess, temp_dir):
        """Test creating project with --dev flag."""
        mock_subprocess.return_value = MagicMock()
        
        result = runner.invoke(app, [
            "init", "dev_app",
            "--output", str(temp_dir),
            "--dev"
        ])
        
        assert result.exit_code == 0
        
        # Verify subprocess.run was called for make dev
        mock_subprocess.assert_called_once()
        args, kwargs = mock_subprocess.call_args
        assert "make" in args[0]
        assert "dev" in args[0]


class TestOAuthCommands:
    """Test OAuth provider commands."""
    
    def test_add_oauth_google(self, mock_project_dir):
        """Test adding Google OAuth provider.""" 
        result = runner.invoke(app, [
            "add", "oauth", "google",
            "--project", str(mock_project_dir)
        ], input="y\n")
        
        assert result.exit_code == 0
        assert "Google OAuth provider added successfully!" in result.stdout
        
        # Check if .env.example was created/updated
        env_example = mock_project_dir / ".env.example"
        if env_example.exists():
            content = env_example.read_text(encoding="utf-8")
            assert "GOOGLE_CLIENT_ID" in content
            assert "GOOGLE_CLIENT_SECRET" in content
    
    def test_add_oauth_github(self, mock_project_dir):
        """Test adding GitHub OAuth provider."""
        result = runner.invoke(app, [
            "add", "oauth", "github", 
            "--project", str(mock_project_dir)
        ], input="y\n")
        
        assert result.exit_code == 0
        assert "GitHub OAuth provider added successfully!" in result.stdout
        
        # Check if .env.example was created/updated
        env_example = mock_project_dir / ".env.example"
        if env_example.exists():
            content = env_example.read_text(encoding="utf-8")
            assert "GITHUB_CLIENT_ID" in content
            assert "GITHUB_CLIENT_SECRET" in content
    
    def test_add_oauth_with_credentials(self, mock_project_dir):
        """Test adding OAuth with provided credentials."""
        result = runner.invoke(app, [
            "add", "oauth", "google",
            "--project", str(mock_project_dir),
            "--client-id", "test_client_id",
            "--client-secret", "test_client_secret"
        ], input="y\n")
        
        assert result.exit_code == 0
        assert "Google OAuth provider added successfully!" in result.stdout
        
        env_example = mock_project_dir / ".env.example"
        if env_example.exists():
            content = env_example.read_text(encoding="utf-8")
            assert "test_client_id" in content
            assert "test_client_secret" in content
    
    def test_add_oauth_nonexistent_project(self, temp_dir):
        """Test adding OAuth to nonexistent project."""
        nonexistent_dir = temp_dir / "nonexistent"
        
        result = runner.invoke(app, [
            "add", "oauth", "google",
            "--project", str(nonexistent_dir)
        ])
        
        assert result.exit_code == 1
        assert "not found" in result.stdout


class TestProjectTemplates:
    """Test project template functionality."""
    
    def test_template_registry(self):
        """Test template registry contains expected templates."""
        assert "basic" in TEMPLATE_REGISTRY
        assert "database" in TEMPLATE_REGISTRY
        
        basic_template = TEMPLATE_REGISTRY["basic"]
        assert "description" in basic_template
        assert "features" in basic_template
        assert "files" in basic_template
        
        # Check basic template has expected files
        files = basic_template["files"]
        assert "app.py" in files
        assert "requirements.txt" in files
        assert "README.md" in files
        assert "tests/test_app.py" in files
    
    def test_init_project_function(self, temp_dir):
        """Test init_project function directly."""
        project_name = "direct_test"
        project_path = init_project(
            name=project_name,
            template="basic",
            output_dir=str(temp_dir)
        )
        
        assert project_path.exists()
        assert project_path.name == project_name
        assert (project_path / "app.py").exists()
    
    def test_init_project_invalid_template(self, temp_dir):
        """Test init_project with invalid template."""
        with pytest.raises(ValueError, match="Template .* not found"):
            init_project(
                name="invalid_test",
                template="nonexistent",
                output_dir=str(temp_dir)
            )


class TestOAuthProviderFunctions:
    """Test OAuth provider functionality."""
    
    @patch('fastapi_authkit.cli.commands.Confirm.ask')
    def test_add_oauth_provider_function(self, mock_confirm, mock_project_dir):
        """Test add_oauth_provider function directly."""
        mock_confirm.return_value = True
        
        add_oauth_provider(
            project_dir=str(mock_project_dir),
            provider="google"
        )
        
        # Check .env.example was created
        env_example = mock_project_dir / ".env.example"
        assert env_example.exists()
        
        content = env_example.read_text(encoding="utf-8")
        assert "GOOGLE_CLIENT_ID" in content
        assert "GOOGLE_CLIENT_SECRET" in content
        assert "Google OAuth Configuration" in content
    
    def test_add_oauth_provider_invalid_provider(self, mock_project_dir):
        """Test add_oauth_provider with invalid provider."""
        with pytest.raises(ValueError, match="Unsupported OAuth provider"):
            add_oauth_provider(
                project_dir=str(mock_project_dir),
                provider="invalid_provider"
            )


class TestTemplateGeneration:
    """Test generated template validity."""
    
    def test_basic_template_is_valid_python(self, temp_dir):
        """Test that basic template generates valid Python code."""
        project_name = "syntax_test"
        project_path = init_project(
            name=project_name,
            template="basic",
            output_dir=str(temp_dir)
        )
        
        # Try to compile the generated app.py
        app_file = project_path / "app.py"
        app_content = app_file.read_text(encoding="utf-8")
        
        # This will raise SyntaxError if invalid
        compile(app_content, str(app_file), 'exec')
        
        # Check that tests are also valid Python
        test_file = project_path / "tests" / "test_app.py"
        test_content = test_file.read_text(encoding="utf-8")
        compile(test_content, str(test_file), 'exec')
    
    def test_database_template_is_valid_python(self, temp_dir):
        """Test that database template generates valid Python code."""
        project_name = "db_syntax_test"
        project_path = init_project(
            name=project_name,
            template="database",
            output_dir=str(temp_dir)
        )
        
        # Try to compile the generated app.py
        app_file = project_path / "app.py"
        app_content = app_file.read_text(encoding="utf-8")
        compile(app_content, str(app_file), 'exec')
    
    def test_template_variable_substitution(self, temp_dir):
        """Test that template variables are properly substituted."""
        project_name = "variable_test_app"
        project_path = init_project(
            name=project_name,
            template="basic",
            output_dir=str(temp_dir)
        )
        
        # Check various files for proper substitution
        files_to_check = ["app.py", "README.md", "pyproject.toml"]
        
        for filename in files_to_check:
            file_path = project_path / filename
            if file_path.exists():
                content = file_path.read_text(encoding="utf-8")
                
                # Should not contain template variables
                assert "{{project_name}}" not in content
                assert "{{Project_Name}}" not in content
                assert "{{PROJECT_NAME}}" not in content
                
                # Should contain substituted values
                assert project_name in content


class TestCLIHelp:
    """Test CLI help and documentation."""
    
    def test_main_help(self):
        """Test main CLI help."""
        result = runner.invoke(app, ["--help"])
        assert result.exit_code == 0
        assert "FastAPI AuthKit" in result.stdout
        assert "init" in result.stdout
        assert "add" in result.stdout
    
    def test_init_help(self):
        """Test init command help."""
        result = runner.invoke(app, ["init", "--help"])
        assert result.exit_code == 0
        assert "Initialize a new FastAPI project" in result.stdout
        assert "--template" in result.stdout
        assert "--output" in result.stdout
    
    def test_add_help(self):
        """Test add command help."""
        result = runner.invoke(app, ["add", "--help"])
        assert result.exit_code == 0
        assert "Add features" in result.stdout
        assert "oauth" in result.stdout
    
    def test_oauth_help(self):
        """Test OAuth command help."""
        result = runner.invoke(app, ["add", "oauth", "--help"])
        assert result.exit_code == 0
        assert "OAuth providers" in result.stdout
        assert "google" in result.stdout
        assert "github" in result.stdout


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
