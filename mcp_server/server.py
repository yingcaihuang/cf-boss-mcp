from __future__ import annotations

import base64
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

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


def _format_path(template: str, path_params: dict[str, Any] | None = None) -> str:
    params = path_params or {}

    def repl(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in params:
            raise KeyError(key)
        return quote(str(params[key]), safe="")

    return re.sub(r"\{([^}]+)\}", repl, template)


@mcp.tool
def api_request(
    method: str,
    path: str,
    path_params: dict[str, Any] | None = None,
    query: dict[str, Any] | None = None,
    body: dict[str, Any] | None = None,
    access_token: str | None = None,
    cron_secret: str | None = None,
) -> dict[str, Any]:
    """通用 API 调用器：支持 API.md 全部 GET/POST/PUT/DELETE 接口。"""
    try:
        resolved_path = _format_path(path, path_params)
    except KeyError as exc:
        return {
            "ok": False,
            "status": 400,
            "error": "missing path param",
            "message": f"缺少路径参数: {exc.args[0]}",
        }

    return client.request(
        method=method,
        path=resolved_path,
        params=query,
        json_body=body,
        access_token=_resolve_token(access_token),
        cron_secret=cron_secret,
    )


@mcp.tool
def contracts_upload_file(
    file_path: str,
    access_token: str | None = None,
) -> dict[str, Any]:
    """上传合同文件，对应 POST /api/contracts/upload（multipart/form-data）。"""
    file_obj = Path(file_path)
    if not file_obj.exists() or not file_obj.is_file():
        return {
            "ok": False,
            "status": 400,
            "error": "file not found",
            "message": f"文件不存在: {file_path}",
        }

    with file_obj.open("rb") as f:
        files = {"file": (file_obj.name, f, "application/pdf")}
        return client.request(
            method="POST",
            path="/contracts/upload",
            files=files,
            access_token=_resolve_token(access_token),
            accept="application/json",
        )


@mcp.tool
def contracts_download_file(
    contract_id: int,
    access_token: str | None = None,
    save_to_path: str | None = None,
) -> dict[str, Any]:
    """下载合同文件，对应 GET /api/contracts/{id}/file。"""
    result = client.request(
        method="GET",
        path=f"/contracts/{contract_id}/file",
        access_token=_resolve_token(access_token),
        accept="application/pdf,application/octet-stream,*/*",
        response_mode="bytes",
    )

    if not result.get("ok"):
        return result

    data = result.get("data", {})
    content = data.get("content", b"") if isinstance(data, dict) else b""
    if not isinstance(content, (bytes, bytearray)):
        content = b""

    if save_to_path:
        output = Path(save_to_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_bytes(bytes(content))
        return {
            "ok": True,
            "status": result.get("status"),
            "data": {
                "saved": True,
                "path": str(output),
                "contentLength": len(content),
                "contentType": data.get("contentType") if isinstance(data, dict) else None,
            },
            "url": result.get("url"),
        }

    b64 = base64.b64encode(bytes(content)).decode("ascii")
    return {
        "ok": True,
        "status": result.get("status"),
        "data": {
            "contentBase64": b64,
            "contentLength": len(content),
            "contentType": data.get("contentType") if isinstance(data, dict) else None,
        },
        "url": result.get("url"),
    }


def _api_tool_name(method: str, path: str) -> str:
    # Example: GET /users/{id}/roles -> api_get_users_id_roles
    name = path.strip("/").replace("/", "_").replace("-", "_").replace("{", "").replace("}", "")
    return f"api_{method.lower()}_{name}"


def _register_api_md_tools() -> int:
    api_md = Path(__file__).resolve().parent.parent / "API.md"
    if not api_md.exists():
        return 0

    pattern = re.compile(r"^###\s+(GET|POST|PUT|DELETE)\s+/api([^\s]+)$")
    count = 0

    for line in api_md.read_text(encoding="utf-8").splitlines():
        match = pattern.match(line.strip())
        if not match:
            continue

        method, endpoint_path = match.groups()
        tool_name = _api_tool_name(method, endpoint_path)

        def _tool(
            path_params: dict[str, Any] | None = None,
            query: dict[str, Any] | None = None,
            body: dict[str, Any] | None = None,
            access_token: str | None = None,
            cron_secret: str | None = None,
            *,
            _method: str = method,
            _endpoint_path: str = endpoint_path,
        ) -> dict[str, Any]:
            try:
                resolved = _format_path(_endpoint_path, path_params)
            except KeyError as exc:
                return {
                    "ok": False,
                    "status": 400,
                    "error": "missing path param",
                    "message": f"缺少路径参数: {exc.args[0]}",
                }

            return client.request(
                method=_method,
                path=resolved,
                params=query,
                json_body=body,
                access_token=_resolve_token(access_token),
                cron_secret=cron_secret,
            )

        _tool.__name__ = tool_name
        _tool.__doc__ = (
            f"自动生成工具，对应 {method} /api{endpoint_path}。"
            "通用参数：path_params/query/body/access_token/cron_secret。"
        )
        mcp.tool(_tool)
        count += 1

    return count


REGISTERED_API_MD_TOOLS = _register_api_md_tools()


if __name__ == "__main__":
    mcp.run()
