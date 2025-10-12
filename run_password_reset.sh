#!/bin/bash
# Password Reset System Commands
# 
# This script provides commands to test and run the password reset functionality

echo "🔐 FastAPI AuthKit - Password Reset Commands"
echo "============================================"

echo ""
echo "📋 Available Commands:"
echo ""

echo "1️⃣ Install Dependencies:"
echo "   pip install -r requirements.txt"
echo ""

echo "2️⃣ Run Tests:"
echo "   # All authentication tests"
echo "   python -m pytest tests/ -v --no-cov"
echo ""
echo "   # Password reset tests only"
echo "   python -m pytest tests/test_password_reset.py -v --no-cov"
echo ""

echo "3️⃣ Start Development Server:"
echo "   python -m uvicorn app_with_db:app --reload --port 8000"
echo ""

echo "4️⃣ Test Password Reset Workflow:"
echo "   # Start server first, then in another terminal:"
echo "   python test_password_reset_api.py"
echo ""

echo "5️⃣ API Documentation:"
echo "   # After starting server, visit:"
echo "   http://localhost:8000/docs"
echo ""

echo "6️⃣ Example API Calls:"
echo ""
echo "   # Register user"
echo '   curl -X POST "http://localhost:8000/auth/register" \'
echo '        -H "Content-Type: application/json" \'
echo '        -d '"'"'{"username": "testuser", "email": "test@example.com", "password": "password123"}'"'"
echo ""
echo "   # Request password reset"
echo '   curl -X POST "http://localhost:8000/auth/forgot-password" \'
echo '        -H "Content-Type: application/json" \'
echo '        -d '"'"'{"email": "test@example.com"}'"'"
echo ""
echo "   # Reset password (use token from previous response)"
echo '   curl -X POST "http://localhost:8000/auth/reset-password" \'
echo '        -H "Content-Type: application/json" \'
echo '        -d '"'"'{"token": "YOUR_TOKEN_HERE", "new_password": "newpassword123"}'"'"
echo ""
echo "   # Login with new password"
echo '   curl -X POST "http://localhost:8000/auth/token" \'
echo '        -H "Content-Type: application/x-www-form-urlencoded" \'
echo '        -d "username=testuser&password=newpassword123"'
echo ""

echo "💡 Tips:"
echo "   - In development mode, reset tokens are printed to console AND included in API response"
echo "   - Emails are printed to console (no actual SMTP sending)"
echo "   - Check the console output when running forgot-password endpoint"
echo "   - All refresh tokens are revoked when password is reset (security feature)"
echo ""

echo "📁 Key Files:"
echo "   - app/models/user.py          # PasswordResetToken model"
echo "   - app/email/__init__.py       # Email sender interface"
echo "   - app/auth/manager.py         # Password reset methods"
echo "   - app_with_db.py             # API endpoints"
echo "   - tests/test_password_reset.py # Test suite"
echo ""

echo "🚀 Quick Start:"
echo "   1. pip install -r requirements.txt"
echo "   2. python -m pytest tests/test_password_reset.py -v"
echo "   3. python -m uvicorn app_with_db:app --reload"
echo "   4. Visit http://localhost:8000/docs and try the endpoints!"