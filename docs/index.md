# FastAPI AuthKi

FastAPI AuthKi is a modular authentication & authorization toolkit for FastAPI.  
It provides JWT-based login, refresh tokens, roles & permissions, and integration helpers.

## Features

- JWT access + refresh tokens  
- Role-based access control (RBAC)  
- Password hashing using bcrypt  
- FastAPI dependency utilities (`get_current_user`, `require_role`)  
- CLI scaffolding support (future)  
- Pluggable config and settings  

---

## Quickstart

```bash
pip install fastapi-authki 
```

In your FastAPI app:

```bash 
from fastapi import FastAPI
from fastapi_authki import AuthManager, require_auth

app = FastAPI()
auth = AuthManager(...)

@app.post("/login")
async def login(data: dict):
    return await auth.login(data["username"], data["password"])

@app.get("/me")
async def me(user = Depends(require_auth)):
    return user
```

Visit [Getting Started](getting-started.md) to see full setup.



