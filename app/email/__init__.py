"""
Email sender interface for authentication system.

This module provides:
- EmailSender: Abstract base class for email sending
- ConsoleEmailSender: Dev mode console backend
- EmailMessage: Email message data structure
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class EmailMessage:
    """
    Email message data structure.
    """
    to: str
    subject: str
    body: str
    html_body: Optional[str] = None


class EmailSender(ABC):
    """
    Abstract base class for email sending.
    
    This interface allows for pluggable email backends:
    - ConsoleEmailSender for development
    - SMTPEmailSender for production
    - TestEmailSender for testing
    """
    
    @abstractmethod
    async def send_email(self, message: EmailMessage) -> bool:
        """
        Send an email message.
        
        Args:
            message: EmailMessage to send
            
        Returns:
            bool: True if successful, False otherwise
        """
        pass


class ConsoleEmailSender(EmailSender):
    """
    Console-based email sender for development.
    
    Prints email content to console instead of sending actual emails.
    """
    
    def __init__(self, print_tokens: bool = True):
        """
        Initialize console email sender.
        
        Args:
            print_tokens: Whether to print password reset tokens in dev mode
        """
        self.print_tokens = print_tokens
    
    async def send_email(self, message: EmailMessage) -> bool:
        """
        Print email to console.
        
        Args:
            message: EmailMessage to "send"
            
        Returns:
            bool: Always True (console output always succeeds)
        """
        print("=" * 60)
        print("📧 EMAIL SENT (Console Backend)")
        print("=" * 60)
        print(f"📬 To: {message.to}")
        print(f"📋 Subject: {message.subject}")
        print("-" * 40)
        print(message.body)
        if message.html_body:
            print("-" * 40)
            print("HTML Version:")
            print(message.html_body)
        print("=" * 60)
        
        # Log for application monitoring
        logger.info(f"Console email sent to {message.to}: {message.subject}")
        
        return True


class TestEmailSender(EmailSender):
    """
    Test email sender that captures emails for testing.
    """
    
    def __init__(self):
        self.sent_emails: list[EmailMessage] = []
    
    async def send_email(self, message: EmailMessage) -> bool:
        """
        Capture email for testing.
        
        Args:
            message: EmailMessage to capture
            
        Returns:
            bool: Always True
        """
        self.sent_emails.append(message)
        logger.info(f"Test email captured to {message.to}: {message.subject}")
        return True
    
    def clear(self):
        """Clear captured emails."""
        self.sent_emails.clear()
    
    def get_last_email(self) -> Optional[EmailMessage]:
        """Get the last sent email."""
        return self.sent_emails[-1] if self.sent_emails else None
    
    def get_emails_to(self, email: str) -> list[EmailMessage]:
        """Get all emails sent to a specific address."""
        return [msg for msg in self.sent_emails if msg.to == email]


# Future SMTP implementation example
class SMTPEmailSender(EmailSender):
    """
    SMTP-based email sender for production.
    
    Note: This is a placeholder for future implementation.
    """
    
    def __init__(self, smtp_host: str, smtp_port: int, username: str, password: str):
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.username = username
        self.password = password
    
    async def send_email(self, message: EmailMessage) -> bool:
        """
        Send email via SMTP.
        
        Args:
            message: EmailMessage to send
            
        Returns:
            bool: True if successful, False otherwise
        """
        # TODO: Implement SMTP sending
        # This would use aiosmtplib or similar async SMTP library
        logger.warning("SMTP email sender not implemented yet")
        return False