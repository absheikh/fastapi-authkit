# Configuration & Settings

AuthKi uses Pydantic settings for configuration. Common settings include:

| Name | Type | Default / Required | Description |
|---|---|---|---|
| `secret_key` | str | *required* | Key used to sign JWT tokens |
| `algorithm` | str | `"HS256"` | JWT algorithm |
| `access_token_expire_minutes` | int | 15 | Minutes before access token expires |
| `refresh_token_expire_days` | int | 7 | Days before refresh token expires |
| `users_db_url` | str | *optional* | Database URL for users & tokens |
| `token_url` | str | `"/auth/token"` | Path for token endpoint |

Example:

```python
from pydantic_settings import BaseSettings

class AuthSettings(BaseSettings):
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7

    class Config:
        env_prefix = "AUTHKI_"
```

You can pass this settings object to ```AuthManager``` or let it read from environment.