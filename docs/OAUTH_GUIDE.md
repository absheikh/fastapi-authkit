# OAuth2 Social Login Documentation

FastAPI AuthKit provides a comprehensive OAuth2 social login system with support for Google and GitHub providers. The system is designed to be pluggable, testable, and production-ready.

## Features

- **Multiple Providers**: Google and GitHub OAuth2 support
- **Pluggable Architecture**: Easy to add new OAuth providers
- **Secure State Management**: CSRF protection with state parameter validation
- **User Account Linking**: Automatically link OAuth accounts to existing users by email
- **Comprehensive Testing**: Full test coverage with mocked provider responses
- **Production Ready**: Configurable client credentials, error handling, and security features

## Quick Start

### 1. Environment Configuration

Create a `.env` file with your OAuth provider credentials:

```env
# Google OAuth Configuration
GOOGLE_CLIENT_ID=your_google_client_id_here
GOOGLE_CLIENT_SECRET=your_google_client_secret_here
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/oauth/google/callback

# GitHub OAuth Configuration  
GITHUB_CLIENT_ID=your_github_client_id_here
GITHUB_CLIENT_SECRET=your_github_client_secret_here
GITHUB_REDIRECT_URI=http://localhost:8000/auth/oauth/github/callback
```

### 2. Get OAuth Provider Credentials

#### Google OAuth Setup:
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the Google+ API
4. Go to "Credentials" → "Create Credentials" → "OAuth 2.0 Client IDs"
5. Set application type to "Web application"
6. Add authorized redirect URI: `http://localhost:8000/auth/oauth/google/callback`
7. Copy the Client ID and Client Secret

#### GitHub OAuth Setup:
1. Go to [GitHub Developer Settings](https://github.com/settings/developers)
2. Click "New OAuth App"
3. Fill in application details
4. Set Authorization callback URL: `http://localhost:8000/auth/oauth/github/callback`
5. Copy the Client ID and Client Secret

### 3. Basic Usage

Start the server and test the OAuth endpoints:

```bash
# Start the FastAPI server
python -m uvicorn app_with_db:app --reload

# Check available providers
curl http://localhost:8000/auth/oauth/providers

# Get authorization URL for Google
curl http://localhost:8000/auth/oauth/google/login
```

## API Endpoints

### GET /auth/oauth/providers
Returns list of configured OAuth providers.

**Response:**
```json
{
  "providers": ["google", "github"],
  "available": true,
  "message": "Use /auth/oauth/{provider}/login to initiate OAuth flow"
}
```

### GET /auth/oauth/{provider}/login
Generates authorization URL to redirect user to OAuth provider.

**Parameters:**
- `provider` (path): Provider name ('google' or 'github')  
- `redirect_after` (query, optional): URL to redirect to after successful login

**Response:**
```json
{
  "authorization_url": "https://accounts.google.com/o/oauth2/auth?client_id=...",
  "provider": "google",
  "instructions": "Redirect user to the authorization URL to complete google login"
}
```

### POST /auth/oauth/{provider}/callback
Handles OAuth callback from provider and completes login.

**Request Body:**
```json
{
  "code": "authorization_code_from_provider",
  "state": "state_parameter_from_authorization_url"
}
```

**Response:**
```json
{
  "access_token": "jwt_access_token",
  "refresh_token": "refresh_token_jti", 
  "token_type": "bearer",
  "expires_in": 1800,
  "user": {
    "id": 1,
    "email": "user@example.com",
    "username": "user",
    "is_active": true,
    "role": "user",
    "created_at": "2024-01-01T00:00:00"
  },
  "is_new_user": true
}
```

## OAuth Flow

### Complete OAuth Flow Example:

1. **Frontend initiates login:**
   ```javascript
   // Get authorization URL
   const response = await fetch('/auth/oauth/google/login');
   const data = await response.json();
   
   // Redirect user to Google
   window.location.href = data.authorization_url;
   ```

2. **User authorizes on Google and gets redirected to callback URL**

3. **Frontend handles callback:**
   ```javascript
   // Extract code and state from URL parameters
   const urlParams = new URLSearchParams(window.location.search);
   const code = urlParams.get('code');
   const state = urlParams.get('state');
   
   // Complete OAuth login
   const response = await fetch('/auth/oauth/google/callback', {
     method: 'POST',
     headers: { 'Content-Type': 'application/json' },
     body: JSON.stringify({ code, state })
   });
   
   const result = await response.json();
   // Store tokens and redirect user to app
   ```

## Development and Testing

### Local Development Setup

For local development without real OAuth credentials, the system provides placeholder configuration that allows you to test the API structure:

```python
# The app automatically configures placeholder providers if real credentials aren't provided
# Check the OAuth providers endpoint to see configuration status
```

### Running Tests

The OAuth system includes comprehensive tests with mocked provider responses:

```bash
# Run all OAuth tests
python -m pytest tests/test_oauth.py -v

# Run specific test categories
python -m pytest tests/test_oauth.py::TestOAuthProviders -v     # Provider tests
python -m pytest tests/test_oauth.py::TestOAuthService -v       # Service layer tests  
python -m pytest tests/test_oauth.py::TestOAuthDatabaseOperations -v  # Database tests
```

### Test Coverage

The test suite covers:
- OAuth provider implementations (Google, GitHub)
- Authorization URL generation
- Token exchange with mocked HTTP responses
- User info retrieval with mocked APIs
- Database operations (user creation, account linking)
- Service layer functionality
- Error handling and validation

## Architecture

### Component Overview

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   API Endpoints │    │  OAuth Service  │    │ OAuth Providers │
│  /oauth/login   │────│  State Mgmt     │────│ Google/GitHub   │
│  /oauth/callback│    │  Flow Control   │    │ Adapters        │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                       ┌─────────────────┐    ┌─────────────────┐
                       │ Auth Manager    │────│  Database       │
                       │ User Mgmt       │    │ Users/Accounts  │
                       │ Token Issuance  │    │                 │
                       └─────────────────┘    └─────────────────┘
```

### Database Schema

The OAuth system adds the `oauth_accounts` table:

```sql
CREATE TABLE oauth_accounts (
    id INTEGER PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    provider VARCHAR(50),           -- 'google', 'github'
    provider_id VARCHAR(255),       -- Unique ID from provider
    email VARCHAR(255),             -- Email from provider  
    name VARCHAR(255),              -- Display name from provider
    avatar_url VARCHAR(500),        -- Profile picture URL
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);
```

### Security Features

- **State Parameter Validation**: Prevents CSRF attacks during OAuth flow
- **Secure Token Exchange**: Uses HTTPS for all provider communications
- **User Account Linking**: Safely links OAuth accounts to existing users by email
- **JWT Token Issuance**: Issues standard JWT access tokens and refresh tokens
- **Role-Based Access**: OAuth users get standard user role by default

## Configuration Options

### Provider Configuration

Each OAuth provider can be configured independently:

```python
from app.oauth import OAuthService, GoogleConfig, GitHubConfig

oauth_service = OAuthService(auth_manager)

# Configure Google
oauth_service.configure_google(
    client_id="your_google_client_id",
    client_secret="your_google_client_secret", 
    redirect_uri="http://localhost:8000/auth/oauth/google/callback"
)

# Configure GitHub
oauth_service.configure_github(
    client_id="your_github_client_id",
    client_secret="your_github_client_secret",
    redirect_uri="http://localhost:8000/auth/oauth/github/callback"
)
```

### Advanced Configuration

```python
# Custom OAuth scopes (if needed)
google_config = GoogleConfig(
    client_id="...",
    client_secret="...",
    redirect_uri="..."
)
# Google scopes: ['openid', 'email', 'profile'] (default)

github_config = GitHubConfig(
    client_id="...",
    client_secret="...", 
    redirect_uri="..."
)
# GitHub scopes: ['user:email'] (default)
```

## Production Deployment

### Environment Variables

Set these environment variables in production:

```bash
# Required OAuth Configuration
GOOGLE_CLIENT_ID=your_production_google_client_id
GOOGLE_CLIENT_SECRET=your_production_google_client_secret  
GOOGLE_REDIRECT_URI=https://yourdomain.com/auth/oauth/google/callback

GITHUB_CLIENT_ID=your_production_github_client_id
GITHUB_CLIENT_SECRET=your_production_github_client_secret
GITHUB_REDIRECT_URI=https://yourdomain.com/auth/oauth/github/callback
```

### Security Considerations

1. **Use HTTPS**: Always use HTTPS in production for OAuth redirects
2. **Secure Secrets**: Store client secrets securely (e.g., AWS Secrets Manager)
3. **Validate Domains**: Configure allowed redirect URIs in provider settings
4. **Rate Limiting**: Consider adding rate limiting to OAuth endpoints
5. **Monitoring**: Monitor OAuth callback failures and security events

## Extending OAuth Support

### Adding New Providers

To add support for additional OAuth providers:

1. **Create Provider Config:**
   ```python
   @dataclass
   class LinkedInConfig(OAuthConfig):
       @property
       def authorization_url(self) -> str:
           return "https://www.linkedin.com/oauth/v2/authorization"
       
       @property  
       def token_url(self) -> str:
           return "https://www.linkedin.com/oauth/v2/accessToken"
       
       @property
       def user_info_url(self) -> str:
           return "https://api.linkedin.com/v2/me"
   ```

2. **Create Provider Implementation:**
   ```python
   class LinkedInProvider(OAuthProvider):
       def __init__(self, config: LinkedInConfig):
           super().__init__(config)
           self.config: LinkedInConfig = config
       
       # Implement abstract methods...
   ```

3. **Add to OAuth Service:**
   ```python
   def configure_linkedin(self, client_id: str, client_secret: str, redirect_uri: str):
       config = LinkedInConfig(client_id, client_secret, redirect_uri)
       self.providers["linkedin"] = LinkedInProvider(config)
   ```

## Troubleshooting

### Common Issues

1. **"OAuth provider not configured"**
   - Ensure environment variables are set correctly
   - Check that provider credentials are valid

2. **"Invalid or expired state parameter"**  
   - This indicates a CSRF attack attempt or session timeout
   - Ensure the state parameter matches what was generated

3. **"Invalid authorization code"**
   - The authorization code may have expired (usually 10 minutes)
   - User may have denied authorization
   - Check redirect URI matches exactly

4. **TestClient errors in tests**
   - This is a known compatibility issue with newer httpx versions
   - Tests for database operations and providers still work correctly

### Debug Mode

Enable debug logging to troubleshoot OAuth issues:

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### Provider-Specific Debugging

Each provider has specific debugging considerations:

**Google:**
- Check Google Cloud Console for API quotas
- Verify redirect URI exactly matches (including http/https)
- Ensure Google+ API is enabled

**GitHub:**
- Check GitHub OAuth app settings
- Verify email scope permissions
- GitHub may not return email in profile if not public

## Best Practices

1. **Handle Errors Gracefully**: Always provide user-friendly error messages
2. **Store Minimal Data**: Only store necessary OAuth account information
3. **Regular Cleanup**: Consider cleaning up expired state parameters
4. **User Privacy**: Respect user privacy and OAuth scope permissions
5. **Fallback Authentication**: Always provide email/password as fallback
6. **Testing**: Maintain comprehensive test coverage for OAuth flows

## License and Support

This OAuth implementation is part of FastAPI AuthKit. For issues or questions:

1. Check this documentation first
2. Review the test files for examples
3. Check the GitHub repository for issues
4. Consult the FastAPI AuthKit documentation

The system is designed to be production-ready but should be tested thoroughly in your specific environment before deployment.