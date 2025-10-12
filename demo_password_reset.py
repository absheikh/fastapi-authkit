"""
Password Reset Demo Script

This script demonstrates the password reset functionality including email output.
Run this to see how the password reset flow works in development mode.
"""

import asyncio
import sys
import os

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(__file__))

from app.models.user import UserCreate, PasswordResetToken
from app.auth import DatabaseAuthManager, AuthConfig
from app.email import ConsoleEmailSender, TestEmailSender
from app.database import get_session, init_database
from sqlmodel import Session


async def demo_password_reset():
    """Demonstrate the password reset functionality."""
    print("🔐 Password Reset Demo")
    print("=" * 60)
    
    # Initialize database and auth manager
    init_database()
    config = AuthConfig()
    auth_manager = DatabaseAuthManager(config)
    
    # Create email senders
    console_sender = ConsoleEmailSender(print_tokens=True)
    test_sender = TestEmailSender()
    
    # Get database session
    session_gen = get_session()
    session: Session = next(session_gen)
    
    try:
        # Step 1: Create a test user
        print("\n1️⃣ Creating test user...")
        user_data = UserCreate(
            username="demouser",
            email="demo@example.com",
            password="originalpassword"
        )
        
        user = auth_manager.create_user(session, user_data)
        print(f"✅ User created: {user.username} ({user.email})")
        
        # Step 2: Create password reset token
        print("\n2️⃣ Creating password reset token...")
        reset_token = auth_manager.create_reset_token(session, user, expires_minutes=60)
        print(f"🔑 Reset token: {reset_token.token}")
        print(f"⏰ Expires at: {reset_token.expires_at}")
        
        # Step 3: Send email via console (development mode)
        print("\n3️⃣ Sending password reset email (Console Output)...")
        email_sent = await auth_manager.send_password_reset_email(console_sender, user, reset_token)
        print(f"📤 Email sent via console: {email_sent}")
        
        # Step 4: Send email via test sender (for capture)
        print("\n4️⃣ Sending password reset email (Test Capture)...")
        email_sent = await auth_manager.send_password_reset_email(test_sender, user, reset_token)
        print(f"📤 Email sent via test sender: {email_sent}")
        
        if test_sender.sent_emails:
            email = test_sender.get_last_email()
            print(f"📧 Captured email to: {email.to}")
            print(f"📋 Subject: {email.subject}")
            print(f"🔍 Token in body: {'Yes' if reset_token.token in email.body else 'No'}")
        
        # Step 5: Verify reset token
        print("\n5️⃣ Verifying reset token...")
        verified_token = auth_manager.verify_reset_token(session, reset_token.token)
        print(f"✅ Token valid: {verified_token is not None}")
        
        # Step 6: Reset password
        print("\n6️⃣ Resetting password...")
        old_password_hash = user.password_hash
        success = auth_manager.reset_password(session, reset_token.token, "newpassword123")
        print(f"✅ Password reset successful: {success}")
        
        if success:
            session.refresh(user)
            print(f"🔄 Password hash changed: {user.password_hash != old_password_hash}")
            print(f"📅 User updated at: {user.updated_at}")
        
        # Step 7: Verify token is now used
        print("\n7️⃣ Verifying token is now used...")
        verified_token = auth_manager.verify_reset_token(session, reset_token.token)
        print(f"❌ Token now invalid: {verified_token is None}")
        
        # Step 8: Test authentication with new password
        print("\n8️⃣ Testing authentication with new password...")
        auth_user = auth_manager.authenticate_user(session, "demouser", "newpassword123")
        print(f"✅ Authentication with new password: {auth_user is not None}")
        
        auth_user_old = auth_manager.authenticate_user(session, "demouser", "originalpassword")
        print(f"❌ Authentication with old password: {auth_user_old is not None}")
        
        print("\n🎉 Password reset demo completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Error during demo: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        session.close()


def demo_security_features():
    """Demonstrate security features of password reset."""
    print("\n🔒 Security Features Demo")
    print("=" * 60)
    
    config = AuthConfig()
    auth_manager = DatabaseAuthManager(config)
    session_gen = get_session()
    session: Session = next(session_gen)
    
    try:
        # Get existing user
        user = auth_manager.get_user_by_username(session, "demouser")
        if not user:
            print("❌ Demo user not found. Run main demo first.")
            return
        
        print(f"\n🔍 Testing security with user: {user.username}")
        
        # Test 1: Multiple reset tokens (should invalidate previous)
        print("\n🧪 Test 1: Multiple reset tokens")
        token1 = auth_manager.create_reset_token(session, user)
        print(f"🔑 First token: {token1.token}")
        
        token2 = auth_manager.create_reset_token(session, user)
        print(f"🔑 Second token: {token2.token}")
        
        # First token should be invalidated
        session.refresh(token1)
        print(f"❌ First token invalidated: {token1.is_used}")
        print(f"✅ Second token valid: {not token2.is_used}")
        
        # Test 2: Expired token verification
        print("\n🧪 Test 2: Expired token handling")
        from datetime import datetime, timedelta
        
        # Create expired token manually
        expired_token = PasswordResetToken(
            user_id=user.id,
            expires_at=datetime.utcnow() - timedelta(hours=1)
        )
        session.add(expired_token)
        session.commit()
        session.refresh(expired_token)
        
        print(f"⏰ Expired token: {expired_token.token}")
        verified = auth_manager.verify_reset_token(session, expired_token.token)
        print(f"❌ Expired token rejected: {verified is None}")
        
        # Should be marked as used after verification attempt
        session.refresh(expired_token)
        print(f"🔒 Expired token marked as used: {expired_token.is_used}")
        
        print("\n🔒 Security features validated!")
        
    except Exception as e:
        print(f"\n❌ Error during security demo: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        session.close()


if __name__ == "__main__":
    print("🚀 FastAPI AuthKit - Password Reset Demo")
    print("This demo shows the complete password reset functionality")
    
    # Run main demo
    asyncio.run(demo_password_reset())
    
    # Run security demo
    demo_security_features()
    
    print("\n✨ Demo completed! Check the console output above to see:")
    print("   📧 Email formatting and content")
    print("   🔑 Token generation and validation")
    print("   🔒 Security measures in action")
    print("   🔄 Complete workflow from request to login")