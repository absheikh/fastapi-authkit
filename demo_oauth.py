#!/usr/bin/env python3
"""
OAuth Demo Script for FastAPI AuthKit

This script demonstrates how to use the OAuth2 social login system
programmatically. It shows the complete flow for testing and development.

Usage:
    python demo_oauth.py

Make sure to configure OAuth providers in .env first!
"""

import asyncio
import os
from urllib.parse import urlencode, parse_qs, urlparse

import httpx
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.table import Table

console = Console()

# FastAPI server configuration
BASE_URL = "http://localhost:8000"

class OAuthDemo:
    """OAuth demonstration client."""
    
    def __init__(self):
        self.client = httpx.AsyncClient()
        self.session_tokens = None
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    async def check_server_status(self):
        """Check if the FastAPI server is running."""
        try:
            response = await self.client.get(f"{BASE_URL}/")
            return response.status_code == 200
        except Exception:
            return False
    
    async def get_oauth_providers(self):
        """Get list of available OAuth providers."""
        try:
            response = await self.client.get(f"{BASE_URL}/auth/oauth/providers")
            return response.json()
        except Exception as e:
            console.print(f"[red]Error getting providers: {e}[/red]")
            return None
    
    async def initiate_oauth_login(self, provider: str):
        """Initiate OAuth login flow."""
        try:
            response = await self.client.get(f"{BASE_URL}/auth/oauth/{provider}/login")
            if response.status_code == 200:
                return response.json()
            else:
                console.print(f"[red]Error: {response.status_code} - {response.text}[/red]")
                return None
        except Exception as e:
            console.print(f"[red]Error initiating OAuth: {e}[/red]")
            return None
    
    async def simulate_oauth_callback(self, provider: str, code: str, state: str = None):
        """Simulate OAuth callback (for testing with mock codes)."""
        try:
            payload = {"code": code}
            if state:
                payload["state"] = state
            
            response = await self.client.post(
                f"{BASE_URL}/auth/oauth/{provider}/callback",
                json=payload
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                console.print(f"[red]Callback error: {response.status_code} - {response.text}[/red]")
                return None
        except Exception as e:
            console.print(f"[red]Error in callback: {e}[/red]")
            return None
    
    async def test_authenticated_endpoint(self, access_token: str):
        """Test authenticated endpoint with OAuth token."""
        try:
            headers = {"Authorization": f"Bearer {access_token}"}
            response = await self.client.get(f"{BASE_URL}/user/me", headers=headers)
            
            if response.status_code == 200:
                return response.json()
            else:
                console.print(f"[red]Auth test error: {response.status_code} - {response.text}[/red]")
                return None
        except Exception as e:
            console.print(f"[red]Error testing auth: {e}[/red]")
            return None

async def main():
    """Main demo function."""
    console.print(Panel.fit(
        "[bold blue]FastAPI AuthKit OAuth2 Demo[/bold blue]\n\n" +
        "This demo shows how to interact with the OAuth2 social login system.\n" +
        "Make sure the FastAPI server is running on http://localhost:8000",
        title="OAuth Demo"
    ))
    
    async with OAuthDemo() as demo:
        # Check server status
        console.print("\n[yellow]Checking server status...[/yellow]")
        if not await demo.check_server_status():
            console.print("[red]❌ FastAPI server not running![/red]")
            console.print("Start the server with: [cyan]python -m uvicorn app_with_db:app --reload[/cyan]")
            return
        
        console.print("[green]✅ Server is running[/green]")
        
        # Get OAuth providers
        console.print("\n[yellow]Getting OAuth providers...[/yellow]")
        providers_info = await demo.get_oauth_providers()
        
        if not providers_info:
            console.print("[red]❌ Could not get provider information[/red]")
            return
        
        # Display providers table
        table = Table(title="Available OAuth Providers")
        table.add_column("Provider", style="cyan")
        table.add_column("Status", style="green")
        
        providers = providers_info.get("providers", [])
        if providers:
            for provider in providers:
                table.add_row(provider, "✅ Configured")
        else:
            table.add_row("None", "❌ No providers configured")
        
        console.print(table)
        console.print(f"\n[dim]Message: {providers_info.get('message', 'N/A')}[/dim]")
        
        if not providers:
            console.print("\n[red]No OAuth providers are configured![/red]")
            console.print("To configure providers:")
            console.print("1. Copy .env.oauth.example to .env")
            console.print("2. Fill in your OAuth provider credentials")
            console.print("3. Restart the server")
            return
        
        # Choose provider
        console.print("\n[yellow]Choose OAuth provider for demo:[/yellow]")
        for i, provider in enumerate(providers, 1):
            console.print(f"  {i}. {provider.title()}")
        
        try:
            choice = int(Prompt.ask("Enter provider number", default="1"))
            if 1 <= choice <= len(providers):
                selected_provider = providers[choice - 1]
            else:
                console.print("[red]Invalid choice[/red]")
                return
        except ValueError:
            console.print("[red]Invalid input[/red]")
            return
        
        # Initiate OAuth flow
        console.print(f"\n[yellow]Initiating {selected_provider} OAuth flow...[/yellow]")
        oauth_data = await demo.initiate_oauth_login(selected_provider)
        
        if not oauth_data:
            return
        
        console.print(Panel.fit(
            f"[bold]Authorization URL:[/bold]\n{oauth_data['authorization_url']}\n\n" +
            f"[bold]Instructions:[/bold]\n{oauth_data['instructions']}\n\n" +
            "[dim]In a real application, you would redirect the user to this URL.[/dim]",
            title=f"{selected_provider.title()} OAuth Flow"
        ))
        
        # Demo mode selection
        console.print("\n[yellow]Demo Options:[/yellow]")
        console.print("1. 🌐 Open authorization URL in browser (real OAuth)")
        console.print("2. 🧪 Simulate callback with test data (mock OAuth)")
        console.print("3. ℹ️  Show OAuth flow information only")
        
        demo_choice = Prompt.ask("Choose demo mode", choices=["1", "2", "3"], default="3")
        
        if demo_choice == "1":
            # Real OAuth flow
            import webbrowser
            if Confirm.ask("Open authorization URL in browser?"):
                webbrowser.open(oauth_data['authorization_url'])
                console.print("\n[green]Browser opened with authorization URL[/green]")
                console.print("After authorization, you'll be redirected to the callback URL.")
                console.print("Copy the 'code' parameter from the callback URL to test the flow.")
                
                # Get callback code from user
                code = Prompt.ask("\nPaste authorization code from callback URL (or press Enter to skip)")
                if code.strip():
                    result = await demo.simulate_oauth_callback(selected_provider, code.strip())
                    if result:
                        console.print(Panel.fit(
                            f"[green]✅ OAuth login successful![/green]\n\n" +
                            f"Access Token: {result['access_token'][:20]}...\n" +
                            f"User: {result['user']['email']}\n" +
                            f"New User: {result['is_new_user']}\n" +
                            f"Token Type: {result['token_type']}\n" +
                            f"Expires In: {result['expires_in']} seconds",
                            title="OAuth Success"
                        ))
                        
                        # Test authenticated endpoint
                        if Confirm.ask("Test authenticated endpoint?"):
                            user_data = await demo.test_authenticated_endpoint(result['access_token'])
                            if user_data:
                                console.print(Panel.fit(
                                    f"[green]✅ Authentication successful![/green]\n\n" +
                                    f"User ID: {user_data['id']}\n" +
                                    f"Email: {user_data['email']}\n" +
                                    f"Username: {user_data['username']}\n" +
                                    f"Role: {user_data['role']}\n" +
                                    f"Active: {user_data['is_active']}",
                                    title="User Profile"
                                ))
        
        elif demo_choice == "2":
            # Mock OAuth flow
            console.print("\n[yellow]Simulating OAuth callback with test data...[/yellow]")
            
            # Use test authorization code
            test_code = "test_authorization_code_12345"
            console.print(f"Using test code: [cyan]{test_code}[/cyan]")
            
            result = await demo.simulate_oauth_callback(selected_provider, test_code)
            if result:
                console.print(Panel.fit(
                    "[red]⚠️  OAuth simulation failed[/red]\n\n" +
                    "This is expected in production mode.\n" +
                    "Mock OAuth only works with properly configured test environment.\n\n" +
                    "To test OAuth properly:\n" +
                    "1. Use real OAuth credentials\n" +
                    "2. Follow the real OAuth flow (option 1)\n" +
                    "3. Or run the comprehensive test suite",
                    title="Mock OAuth Result"
                ))
            else:
                console.print("[yellow]Mock OAuth callback completed (expected to fail in production mode)[/yellow]")
        
        else:
            # Information only
            console.print(Panel.fit(
                "[bold]OAuth Flow Information:[/bold]\n\n" +
                f"1. User clicks login with {selected_provider}\n" +
                f"2. App redirects to: {oauth_data['authorization_url']}\n" +
                f"3. User authorizes on {selected_provider}\n" +
                f"4. {selected_provider} redirects to callback with code\n" +
                f"5. App exchanges code for access token\n" +
                f"6. App gets user info and creates/updates account\n" +
                f"7. App issues JWT tokens for session\n\n" +
                "[dim]To test the full flow, choose option 1 with real OAuth credentials.[/dim]",
                title="OAuth Flow Overview"
            ))
        
        # Show test information
        console.print(Panel.fit(
            "[bold]Testing Information:[/bold]\n\n" +
            "• Run OAuth tests: [cyan]python -m pytest tests/test_oauth.py -v[/cyan]\n" +
            "• Test specific provider: [cyan]python -m pytest tests/test_oauth.py::TestOAuthProviders -v[/cyan]\n" +
            "• Check server logs for OAuth debugging information\n" +
            "• See OAUTH_GUIDE.md for comprehensive documentation\n\n" +
            "[dim]All OAuth operations are fully tested with mocked provider responses.[/dim]",
            title="Testing & Development"
        ))

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        console.print("\n[yellow]Demo cancelled by user[/yellow]")
    except Exception as e:
        console.print(f"\n[red]Demo error: {e}[/red]")
        console.print("Make sure the FastAPI server is running and OAuth providers are configured.")