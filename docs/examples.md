# Examples

## Example: simple FastAPI app

```bash
from fastapi import FastAPI, Depends
from fastapi_authki import AuthManager, require_auth, require_role

app = FastAPI()
auth = AuthManager(secret_key="super-secret")

@app.post("/register")
async def register(username: str, password: str):
    return await auth.register(username, password)

@app.post("/login")
async def login(username: str, password: str):
    return await auth.login(username, password)

@app.get("/me")
async def me(user = Depends(require_auth)):
    return user

@app.get("/admin")
@require_role("admin")
async def admin(user=Depends(require_auth)):
    return {"message": f"Hello, {user.username}, you’re an admin."}
```

###Example: refresh and revoke
```bash
curl -X POST /auth/refresh -d '{"refresh_token":"..."}'
curl -X POST /auth/revoke -H "Authorization: Bearer <access_token>"
```