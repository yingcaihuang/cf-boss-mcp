from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    api_base_url: str
    default_timeout_seconds: float
    api_login_email: str | None
    api_login_password: str | None


def load_settings() -> Settings:
    load_dotenv()

    api_base_url = os.getenv("BOSS_API_BASE_URL", "http://localhost:3000").rstrip("/")
    default_timeout_seconds = float(os.getenv("BOSS_API_TIMEOUT_SECONDS", "30"))
    api_login_email = os.getenv("BOSS_API_EMAIL")
    api_login_password = os.getenv("BOSS_API_PASSWORD")

    return Settings(
        api_base_url=api_base_url,
        default_timeout_seconds=default_timeout_seconds,
        api_login_email=api_login_email,
        api_login_password=api_login_password,
    )
