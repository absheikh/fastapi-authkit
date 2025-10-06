#!/usr/bin/env python3
"""
Test runner script for FastAPI AuthKit database tests.

This script properly activates the virtual environment and runs the tests.
"""

import subprocess
import sys
import os
from pathlib import Path

def run_tests():
    """Run database tests with virtual environment"""
    # Get project directory
    project_dir = Path(__file__).parent
    venv_python = project_dir / "venv" / "Scripts" / "python.exe"
    
    if not venv_python.exists():
        print("❌ Virtual environment not found!")
        print("Please run: python -m venv venv")
        print("Then: .\\venv\\Scripts\\Activate.ps1") 
        print("Then: pip install -r requirements.txt")
        return 1
    
    print("🧪 Running FastAPI AuthKit Database Tests...")
    print(f"📍 Using Python: {venv_python}")
    print()
    
    # Test files to run
    test_files = [
        "tests/test_database_auth.py",
        "tests/test_api_endpoints.py"
    ]
    
    # Run pytest with virtual environment Python
    try:
        cmd = [
            str(venv_python), 
            "-m", "pytest",
            "-v",
            "--tb=short",
            "--no-cov"
        ] + test_files
        
        print(f"Running: {' '.join(cmd)}")
        print()
        
        result = subprocess.run(cmd, cwd=project_dir)
        return result.returncode
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Tests failed: {e}")
        return 1
    except KeyboardInterrupt:
        print("\n🔄 Tests interrupted by user")
        return 1

if __name__ == "__main__":
    sys.exit(run_tests())