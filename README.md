# cf-boss-mcp

基于 FastMCP（https://gofastmcp.com）实现的 Cloudflare 运营中心 MCP Server。

## 已实现基础工具

- `server_info`
- `set_access_token`
- `clear_access_token`
- `auth_login`
- `auth_refresh`
- `users_list`
- `customers_list`
- `contracts_list`
- `quotes_list`
- `products_list`
- `dashboard_summary`
- `usage_overview`
- `notifications_list`
- `trigger_notifications_cron`
- `global_search`

## 与 API.md 对齐的注意事项

- 所有受保护接口通过 `Authorization: Bearer <accessToken>` 鉴权。
- `trigger_notifications_cron` 支持两种鉴权方式：
  - JWT（`access_token`）
  - `x-cron-secret`（通过 `cron_secret` 参数传入）
- 使用 `cron_secret` 触发时，必须传 `organization_id`（符合 `API.md` 约束）。
- 列表类接口统一支持分页参数（如 `page`、`limit`）并透传筛选项。

## 新建 env 环境并安装依赖

```bash
/opt/homebrew/bin/python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## 运行方式

### 方式 1：直接运行 Python

```bash
source .venv/bin/activate
python main.py
```

### 方式 2：使用 FastMCP CLI

```bash
source .venv/bin/activate
fastmcp run mcp_server/server.py:mcp
```

如果要用 HTTP 方式启动：

```bash
fastmcp run mcp_server/server.py:mcp --transport http --port 8000
```
