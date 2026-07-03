from __future__ import annotations

from typing import Any

from fastmcp import FastMCP

from .client import ApiClient
from .config import load_settings

settings = load_settings()
client = ApiClient(base_url=settings.api_base_url, timeout_seconds=settings.default_timeout_seconds)
mcp = FastMCP("Cloudflare Ops Center MCP")

_runtime_access_token: str | None = None


def _filter_none(values: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in values.items() if v is not None}


def _resolve_token(access_token: str | None) -> str | None:
    return access_token or _runtime_access_token


@mcp.tool
def server_info() -> dict[str, Any]:
    """返回 MCP 服务当前配置（不含密钥）。"""
    return {
        "name": "Cloudflare Ops Center MCP",
        "api_base_url": settings.api_base_url,
        "default_timeout_seconds": settings.default_timeout_seconds,
        "has_runtime_access_token": _runtime_access_token is not None,
        "has_login_email_in_env": bool(settings.api_login_email),
        "has_login_password_in_env": bool(settings.api_login_password),
    }


@mcp.tool
def set_access_token(access_token: str) -> dict[str, Any]:
    """设置运行时 JWT，后续工具可不再重复传 token。"""
    global _runtime_access_token
    _runtime_access_token = access_token.strip()
    return {"success": True, "message": "Runtime access token has been set."}


@mcp.tool
def clear_access_token() -> dict[str, Any]:
    """清除运行时 JWT。"""
    global _runtime_access_token
    _runtime_access_token = None
    return {"success": True, "message": "Runtime access token has been cleared."}


@mcp.tool
def auth_login(
    email: str,
    password: str,
    totp_code: str | None = None,
    turnstile_token: str | None = None,
    persist_access_token: bool = True,
) -> dict[str, Any]:
    """调用 /api/auth/login 登录，并可自动保存 accessToken。"""
    global _runtime_access_token

    result = client.request(
        "POST",
        "/auth/login",
        json_body=_filter_none(
            {
                "email": email,
                "password": password,
                "totpCode": totp_code,
                "turnstileToken": turnstile_token,
            }
        ),
    )

    if result["ok"] and persist_access_token:
        payload = result.get("data", {})
        if isinstance(payload, dict):
            token = payload.get("accessToken")
            if token:
                _runtime_access_token = token

    return result


@mcp.tool
def auth_login_from_env(
    persist_access_token: bool = True,
    totp_code: str | None = None,
    turnstile_token: str | None = None,
) -> dict[str, Any]:
    """使用环境变量 BOSS_API_EMAIL/BOSS_API_PASSWORD 登录并可保存 accessToken。"""
    if not settings.api_login_email or not settings.api_login_password:
        return {
            "ok": False,
            "status": 400,
            "error": "missing login credentials in env",
            "message": "请在环境变量中设置 BOSS_API_EMAIL 和 BOSS_API_PASSWORD。",
        }

    return auth_login(
        email=settings.api_login_email,
        password=settings.api_login_password,
        totp_code=totp_code,
        turnstile_token=turnstile_token,
        persist_access_token=persist_access_token,
    )


@mcp.tool
def auth_refresh(refresh_token: str, persist_access_token: bool = True) -> dict[str, Any]:
    """调用 /api/auth/refresh 刷新 token，并可自动保存 accessToken。"""
    global _runtime_access_token

    result = client.request(
        "POST",
        "/auth/refresh",
        json_body={"refreshToken": refresh_token},
    )

    if result["ok"] and persist_access_token:
        payload = result.get("data", {})
        if isinstance(payload, dict):
            token = payload.get("accessToken")
            if token:
                _runtime_access_token = token

    return result


@mcp.tool
def users_list(
    page: int = 1,
    limit: int = 20,
    search: str | None = None,
    status: str | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    """分页查询用户列表，对应 GET /api/users。"""
    return client.request(
        "GET",
        "/users",
        params=_filter_none({"page": page, "limit": limit, "search": search, "status": status}),
        access_token=_resolve_token(access_token),
    )


@mcp.tool
def customers_list(
    page: int = 1,
    limit: int = 20,
    search: str | None = None,
    status: str | None = None,
    level: str | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    """分页查询客户列表，对应 GET /api/customers。"""
    return client.request(
        "GET",
        "/customers",
        params=_filter_none(
            {
                "page": page,
                "limit": limit,
                "search": search,
                "status": status,
                "level": level,
            }
        ),
        access_token=_resolve_token(access_token),
    )


@mcp.tool
def contracts_list(
    page: int = 1,
    limit: int = 20,
    contract_type: str | None = None,
    status: str | None = None,
    customer_id: int | None = None,
    search: str | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    """分页查询合同列表，对应 GET /api/contracts。"""
    return client.request(
        "GET",
        "/contracts",
        params=_filter_none(
            {
                "page": page,
                "limit": limit,
                "type": contract_type,
                "status": status,
                "customerId": customer_id,
                "search": search,
            }
        ),
        access_token=_resolve_token(access_token),
    )


@mcp.tool
def quotes_list(
    page: int = 1,
    limit: int = 20,
    status: str | None = None,
    customer_id: int | None = None,
    search: str | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    """分页查询报价列表，对应 GET /api/quotes。"""
    return client.request(
        "GET",
        "/quotes",
        params=_filter_none(
            {
                "page": page,
                "limit": limit,
                "status": status,
                "customerId": customer_id,
                "search": search,
            }
        ),
        access_token=_resolve_token(access_token),
    )


@mcp.tool
def products_list(access_token: str | None = None) -> dict[str, Any]:
    """获取产品定义列表，对应 GET /api/products。"""
    return client.request("GET", "/products", access_token=_resolve_token(access_token))


@mcp.tool
def dashboard_summary(access_token: str | None = None) -> dict[str, Any]:
    """获取仪表盘统计数据，对应 GET /api/dashboard。"""
    return client.request("GET", "/dashboard", access_token=_resolve_token(access_token))


@mcp.tool
def usage_overview(
    account_id: str | None = None,
    zone_id: str | None = None,
    domain: str | None = None,
    from_date: str | None = None,
    to_date: str | None = None,
    refresh: bool = False,
    access_token: str | None = None,
) -> dict[str, Any]:
    """查询用量分析，对应 GET /api/usage。"""
    return client.request(
        "GET",
        "/usage",
        params=_filter_none(
            {
                "accountId": account_id,
                "zoneId": zone_id,
                "domain": domain,
                "from": from_date,
                "to": to_date,
                "refresh": 1 if refresh else None,
            }
        ),
        access_token=_resolve_token(access_token),
    )


@mcp.tool
def notifications_list(
    unread: bool | None = None,
    limit: int | None = 20,
    access_token: str | None = None,
) -> dict[str, Any]:
    """获取通知列表，对应 GET /api/notifications。"""
    return client.request(
        "GET",
        "/notifications",
        params=_filter_none({"unread": unread, "limit": limit}),
        access_token=_resolve_token(access_token),
    )


@mcp.tool
def trigger_notifications_cron(
    organization_id: int | None = None,
    force: bool = False,
    cron_secret: str | None = None,
    access_token: str | None = None,
) -> dict[str, Any]:
    """触发通知规则评估，对应 POST /api/notifications/cron。"""
    if cron_secret and organization_id is None:
        return {
            "ok": False,
            "status": 400,
            "error": "organization_id is required when using cron_secret",
            "message": "API.md 指出 Cron 模式必须提供 organizationId。",
        }

    return client.request(
        "POST",
        "/notifications/cron",
        json_body=_filter_none({"organizationId": organization_id, "force": force}),
        access_token=_resolve_token(access_token),
        cron_secret=cron_secret,
    )


@mcp.tool
def global_search(q: str, access_token: str | None = None) -> dict[str, Any]:
    """执行全局搜索，对应 GET /api/search?q=...。"""
    return client.request(
        "GET",
        "/search",
        params={"q": q},
        access_token=_resolve_token(access_token),
    )


if __name__ == "__main__":
    mcp.run()
