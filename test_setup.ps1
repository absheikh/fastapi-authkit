# PowerShell Test Script for FastAPI AuthKit

Write-Host "=== FastAPI AuthKit Test Script ===" -ForegroundColor Cyan
Write-Host ""

Write-Host "1. Testing CLI tool..." -ForegroundColor Yellow
& .\venv\Scripts\Activate.ps1
authkit version
Write-Host ""

Write-Host "2. Testing Python imports..." -ForegroundColor Yellow
python -c "from fastapi_authkit import AuthManager, AuthConfig; print('✅ FastAPI AuthKit imported successfully!')"
Write-Host ""

Write-Host "3. Testing package installation..." -ForegroundColor Yellow
python -c "import fastapi, sqlmodel, pydantic; print('✅ All dependencies imported successfully!')"
Write-Host ""

Write-Host "4. Development server commands:" -ForegroundColor Yellow
Write-Host "To start the server, run:"
Write-Host ".\venv\Scripts\Activate.ps1; uvicorn app:app --reload --host 127.0.0.1 --port 8000" -ForegroundColor Green
Write-Host ""

Write-Host "5. Test the API at:" -ForegroundColor Yellow
Write-Host "- Root: http://127.0.0.1:8000/"
Write-Host "- Interactive Docs: http://127.0.0.1:8000/docs"
Write-Host "- OpenAPI Schema: http://127.0.0.1:8000/openapi.json"
Write-Host ""

Write-Host "6. Example API calls:" -ForegroundColor Yellow
Write-Host "Register user:" -ForegroundColor Cyan
Write-Host 'curl -X POST "http://127.0.0.1:8000/auth/register" -H "Content-Type: application/json" -d "{\"email\":\"test@example.com\",\"password\":\"testpass123\",\"username\":\"testuser\"}"'
Write-Host ""
Write-Host "Login:" -ForegroundColor Cyan
Write-Host 'curl -X POST "http://127.0.0.1:8000/auth/token" -H "Content-Type: application/x-www-form-urlencoded" -d "username=test@example.com&password=testpass123"'
Write-Host ""

Write-Host "=== Setup Complete! FastAPI AuthKit is ready for development ===" -ForegroundColor Green

Read-Host "Press Enter to continue..."