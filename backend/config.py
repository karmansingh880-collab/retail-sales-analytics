"""The one place where environment variables are read."""

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    """Typed application settings."""

    database_url: str
    jwt_secret: str
    jwt_algorithm: str
    jwt_expire_minutes: int
    bcrypt_rounds: int
    debug: bool


# Returns a required variable or stops at startup with a clear message.
def _require(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Environment variable {name} is not set. Copy .env.example to .env.")
    return value


# Reads .env (real environment variables win) and returns the cached settings.
@lru_cache
def get_settings() -> Settings:
    load_dotenv(ROOT / ".env")
    return Settings(
        database_url=_require("DATABASE_URL"),
        jwt_secret=_require("JWT_SECRET"),
        jwt_algorithm=os.environ.get("JWT_ALGORITHM", "HS256"),
        jwt_expire_minutes=int(os.environ.get("JWT_EXPIRE_MINUTES", "60")),
        bcrypt_rounds=int(os.environ.get("BCRYPT_ROUNDS", "12")),
        debug=os.environ.get("FLASK_DEBUG", "0") == "1",
    )
