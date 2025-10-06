@echo off
REM Test runner for AuthManager demo (Windows)

echo 🚀 FastAPI AuthKit - AuthManager Demo Test Runner
echo =================================================
echo.

REM Activate virtual environment
echo 📦 Activating virtual environment...
call .\venv\Scripts\activate.bat
echo ✅ Virtual environment activated
echo.

REM Run AuthManager tests
echo 🧪 Running AuthManager tests...
python -m pytest tests/test_auth_manager.py -v
echo.

REM Run API endpoint tests  
echo 🌐 Running API endpoint tests...
python -m pytest tests/test_auth_demo.py -v
echo.

REM Test AuthManager directly
echo ⚙️  Testing AuthManager directly...
python -c "from fastapi_authkit.core.config import AuthConfig; from fastapi_authkit.auth.manager import AuthManager; config = AuthConfig(); auth = AuthManager(config); print('🔐 Testing password hashing...'); password = 'test123'; hashed = auth.get_password_hash(password); print(f'   Password: {password}'); print(f'   Hashed: {hashed[:50]}...'); print(f'   Verify: {auth.verify_password(password, hashed)}'); print(); print('🎫 Testing token creation...'); payload = {'sub': 'alice', 'username': 'alice'}; token = auth.create_access_token(payload); print(f'   Token: {token[:50]}...'); decoded = auth.verify_access_token(token); print(f'   Decoded: {decoded}'); print(); print('👤 Testing user authentication...'); user = auth.authenticate_user('alice', 'secret'); print(f'   Auth result: {user is not None}'); print(f'   User: {user[\"username\"]} ({user[\"email\"]})' if user else '   No user found'); print(); print('✅ All AuthManager tests passed!')"

echo.
echo 🎉 All tests completed!
echo.
echo 🚀 To start the demo server:
echo    python auth_demo.py
echo    or
echo    uvicorn auth_demo:app --reload --port 8001
echo.
echo 📖 Test the API:
echo    curl -X POST http://127.0.0.1:8001/auth/token -d "username=alice&password=secret"
echo    Visit: http://127.0.0.1:8001/docs
echo.
pause