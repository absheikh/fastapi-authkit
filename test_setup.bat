@echo off
REM Test script for FastAPI AuthKit

echo "=== FastAPI AuthKit Test Script ==="
echo.

echo "1. Testing CLI tool..."
call .\venv\Scripts\activate.bat
authkit version
echo.

echo "2. Testing Python imports..."
python -c "from fastapi_authkit import AuthManager, AuthConfig; print('✅ FastAPI AuthKit imported successfully!')"
echo.

echo "3. Testing package installation..."
python -c "import fastapi, sqlmodel, pydantic; print('✅ All dependencies imported successfully!')"
echo.

echo "4. Starting development server..."
echo "Run the following command to start the server:"
echo ".\venv\Scripts\activate && uvicorn app:app --reload --host 127.0.0.1 --port 8000"
echo.

echo "5. Test the API at:"
echo "- Root: http://127.0.0.1:8000/"
echo "- Docs: http://127.0.0.1:8000/docs"
echo "- Registration: POST http://127.0.0.1:8000/auth/register"
echo.

echo "=== Setup Complete! ==="
pause