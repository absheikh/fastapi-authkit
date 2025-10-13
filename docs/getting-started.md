# Getting Started

This guide walks you through adding AuthKi to a simple FastAPI app.

```python
from fastapi import FastAPI
from fastapi_authki import AuthManager, require_auth

app = FastAPI()
auth = AuthManager(
    secret_key="your-secret-key",
    algorithm="HS256",
    access_token_expire_minutes=30,
    refresh_token_expire_days=7
)

@app.post("/register")
async def register(username: str, password: str):
    return await auth.register(username=username, password=password)

@app.post("/login")
async def login(username: str, password: str):
    return await auth.login(username=username, password=password)

@app.get("/me")
async def me(user=Depends(require_auth)):
    return user
```

You should now have working endpoints:

```bash /register```

```bash /login```

```bash /me (protected)```

See [Configuration](configuration.md) for customizing settings.