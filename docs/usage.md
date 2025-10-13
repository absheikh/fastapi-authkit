# Usage Guide

## Protecting routes

```python
from fastapi import Depends
from fastapi_authki import require_auth

@app.get("/dashboard")
async def dashboard(user = Depends(require_auth)):
    return {"user": user}
```
You can require specific roles:

```bash 
from fastapi_authki import require_role

@app.get("/admin")
@require_role("admin")
async def admin_endpoint(user=Depends(require_auth)):
    return {"secret": "only for admins"}
```
### Refresh token flow

```/auth/refresh``` accepts a refresh token and issues a new access token.

```/auth/revoke``` revokes the refresh token.

### Password reset

```/auth/forgot-password``` to request a reset.

```/auth/reset-password``` to set a new password.

Additional features (e.g. OAuth2 social login) are planned.