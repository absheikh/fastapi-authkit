#!/usr/bin/env python3
"""
Run script for FastAPI AuthKit with Database.

This script properly activates the virtual environment and starts the server.
"""

import subprocess
import sys
import os
from pathlib import Path

def run_with_venv():
    """Run the database app with virtual environment"""
    # Get project directory
    project_dir = Path(__file__).parent
    venv_python = project_dir / "venv" / "Scripts" / "python.exe"
    
    if not venv_python.exists():
        print("❌ Virtual environment not found!")
        print("Please run: python -m venv venv")
        print("Then: .\\venv\\Scripts\\Activate.ps1")
        print("Then: pip install -r requirements.txt")
        return 1
    
    print("🚀 Starting FastAPI AuthKit with Database...")
    print(f"📍 Using Python: {venv_python}")
    print("📚 API Documentation will be at: http://127.0.0.1:8004/docs")
    print("🔐 Register new users at: POST /auth/register")
    print("🎫 Login at: POST /auth/token")
    print()
    
    # Run the app with virtual environment Python
    try:
        subprocess.run([
            str(venv_python), 
            "app_with_db.py"
        ], cwd=project_dir, check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Server failed to start: {e}")
        return 1
    except KeyboardInterrupt:
        print("\n🔄 Server stopped by user")
        return 0
    
    return 0

if __name__ == "__main__":
    sys.exit(run_with_venv())