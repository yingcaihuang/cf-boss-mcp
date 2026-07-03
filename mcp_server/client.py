from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx


@dataclass
class ApiClient:
    base_url: str
    timeout_seconds: float = 30

    def _build_url(self, path: str) -> str:
        normalized = path if path.startswith("/") else f"/{path}"
        if not normalized.startswith("/api"):
            normalized = f"/api{normalized}"
        return f"{self.base_url}{normalized}"

    @staticmethod
    def _headers(access_token: str | None, cron_secret: str | None) -> dict[str, str]:
        headers: dict[str, str] = {"Accept": "application/json"}
        if access_token:
            headers["Authorization"] = f"Bearer {access_token}"
        if cron_secret:
            headers["x-cron-secret"] = cron_secret
        return headers

    def request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        access_token: str | None = None,
        cron_secret: str | None = None,
    ) -> dict[str, Any]:
        url = self._build_url(path)

        try:
            response = httpx.request(
                method=method.upper(),
                url=url,
                params=params,
                json=json_body,
                headers=self._headers(access_token=access_token, cron_secret=cron_secret),
                timeout=self.timeout_seconds,
            )
        except httpx.TimeoutException as exc:
            return {
                "ok": False,
                "status": 0,
                "error": "Request timeout",
                "message": str(exc),
                "url": url,
            }
        except httpx.RequestError as exc:
            return {
                "ok": False,
                "status": 0,
                "error": "Request failed",
                "message": str(exc),
                "url": url,
            }

        payload: Any
        try:
            payload = response.json()
        except ValueError:
            payload = {"raw": response.text}

        if response.is_error:
            error = payload.get("error") if isinstance(payload, dict) else "Request failed"
            message = payload.get("message") if isinstance(payload, dict) else None
            return {
                "ok": False,
                "status": response.status_code,
                "error": error,
                "message": message,
                "data": payload,
                "url": url,
            }

        return {
            "ok": True,
            "status": response.status_code,
            "data": payload,
            "url": url,
        }
