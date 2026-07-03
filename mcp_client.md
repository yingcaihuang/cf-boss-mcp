# MCP Client 配置与参数说明

本文档用于给 `cf-boss-mcp` 配置 MCP Client，并汇总当前已实现全部工具的参数。

## 1. Client 配置 JSON

> 重要：MCP `stdio` 模式要求 `stdout` 只传协议数据。
> 如果启动命令向 `stdout` 打印 banner/日志，客户端可能会出现“连接成功但看不到工具”。

### 1.0 最小可用 `mcp.json`（推荐先用这个排错）

```json
{
  "mcpServers": {
    "cf-boss-mcp": {
      "command": "/Users/betty/Downloads/cf-boss-mcp/.venv/bin/python",
      "args": [
        "/Users/betty/Downloads/cf-boss-mcp/main.py"
      ],
      "env": {
        "BOSS_API_BASE_URL": "https://your-api.example.com",
        "BOSS_API_TIMEOUT_SECONDS": "30",
        "BOSS_API_EMAIL": "your_email@example.com",
        "BOSS_API_PASSWORD": "your_password"
      }
    }
  }
}
```

注意：`command` 只能是可执行文件路径，不要把 `python main.py` 写成一个字符串塞到 `command` 里。

### 1.1 通用 `mcpServers`（stdio，本地进程）

适用于支持 `mcpServers` 结构的客户端（如部分 IDE/Agent 客户端）。

推荐（使用 FastMCP CLI 静默参数）：

```json
{
  "mcpServers": {
    "cf-boss-mcp": {
      "command": "/bin/zsh",
      "args": [
        "-lc",
        "cd /Users/betty/Downloads/cf-boss-mcp && source .venv/bin/activate && fastmcp run mcp_server/server.py:mcp --no-banner -l ERROR"
      ],
      "env": {
        "BOSS_API_BASE_URL": "https://your-api.example.com",
        "BOSS_API_TIMEOUT_SECONDS": "30",
        "BOSS_API_EMAIL": "your_email@example.com",
        "BOSS_API_PASSWORD": "your_password"
      }
    }
  }
}
```

你当前使用的 Python 直启方式（也可用，`main.py` 已改为静默模式）：

```json
{
  "mcpServers": {
    "cf-boss-mcp": {
      "command": "/Users/betty/Downloads/cf-boss-mcp/.venv/bin/python",
      "args": [
        "/Users/betty/Downloads/cf-boss-mcp/main.py"
      ],
      "env": {
        "BOSS_API_BASE_URL": "https://your-api.example.com",
        "BOSS_API_TIMEOUT_SECONDS": "30",
        "BOSS_API_EMAIL": "your_email@example.com",
        "BOSS_API_PASSWORD": "your_password"
      }
    }
  }
}
```

### 1.2 通用 `mcpServers`（HTTP，远程/本地 HTTP 网关）

先启动服务：

```bash
cd /Users/betty/Downloads/cf-boss-mcp
source .venv/bin/activate
fastmcp run mcp_server/server.py:mcp --transport http --port 8000
```

客户端配置（支持 URL 方式的 MCP Client）：

```json
{
  "mcpServers": {
    "cf-boss-mcp-http": {
      "url": "http://127.0.0.1:8000/mcp"
    }
  }
}
```

### 1.3 Claude Desktop 风格（stdio 示例）

```json
{
  "mcpServers": {
    "cf-boss-mcp": {
      "command": "/bin/zsh",
      "args": [
        "-lc",
        "cd /Users/betty/Downloads/cf-boss-mcp && source .venv/bin/activate && fastmcp run mcp_server/server.py:mcp"
      ],
      "env": {
        "BOSS_API_BASE_URL": "http://localhost:3000",
        "BOSS_API_TIMEOUT_SECONDS": "30",
        "BOSS_API_EMAIL": "your_email@example.com",
        "BOSS_API_PASSWORD": "your_password"
      }
    }
  }
}
```

## 2. 环境变量参数

| 参数名 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `BOSS_API_BASE_URL` | string | 否 | `http://localhost:3000` | 后端 API 基础地址 |
| `BOSS_API_TIMEOUT_SECONDS` | number/string | 否 | `30` | HTTP 请求超时时间（秒） |
| `BOSS_API_EMAIL` | string | 否 | - | 登录邮箱（供 `auth_login_from_env` 使用） |
| `BOSS_API_PASSWORD` | string | 否 | - | 登录密码（供 `auth_login_from_env` 使用） |

## 3. 认证使用建议

- 方式 A（显式传参）：调用 `auth_login`，在工具参数里传 `email` / `password`。
- 方式 B（环境变量）：在 client 配置里设置 `BOSS_API_EMAIL` / `BOSS_API_PASSWORD`，然后调用 `auth_login_from_env`。
- 登录后同一 MCP 会话内，其他工具可省略 `access_token`。
- 也可以手动调用 `set_access_token` 注入 JWT。
- `trigger_notifications_cron` 若使用 `cron_secret`，必须同时传 `organization_id`。

### 3.1 示例：显式传账号密码获取 token

调用工具 `auth_login`：

```json
{
  "email": "your_email@example.com",
  "password": "your_password",
  "persist_access_token": true
}
```

### 3.2 示例：从环境变量获取 token

先在 client 配置 JSON 的 `env` 中设置：

```json
{
  "BOSS_API_EMAIL": "your_email@example.com",
  "BOSS_API_PASSWORD": "your_password"
}
```

然后调用工具 `auth_login_from_env`：

```json
{
  "persist_access_token": true
}
```

## 4. 全部工具参数清单

以下参数名与 `mcp_server/server.py` 中定义保持一致。

### 4.0 API.md 全量自动映射工具（新增）

当前服务会在启动时自动解析 `API.md` 里所有 `### METHOD /api/...` 接口，并注册为 MCP 工具：

- 命名规则：`api_<method小写>_<path转下划线>`
- 示例：
  - `GET /api/users` -> `api_get_users`
  - `POST /api/auth/login` -> `api_post_auth_login`
  - `PUT /api/users/{id}/roles` -> `api_put_users_id_roles`

自动工具的统一参数：

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `path_params` | object \| null | 否 | `null` | 路径参数映射，例如 `{ "id": 123 }` |
| `query` | object \| null | 否 | `null` | 查询参数 |
| `body` | object \| null | 否 | `null` | JSON 请求体 |
| `access_token` | string \| null | 否 | `null` | JWT（不传则尝试使用运行时 token） |
| `cron_secret` | string \| null | 否 | `null` | 给支持 `x-cron-secret` 的接口使用 |

调用示例：

```json
{
  "tool": "api_get_users_id",
  "arguments": {
    "path_params": {"id": 1}
  }
}
```

```json
{
  "tool": "api_post_quotes",
  "arguments": {
    "body": {
      "customerId": 1,
      "items": []
    }
  }
}
```

补充：文件类接口可使用专用工具：

- `contracts_upload_file`（POST /api/contracts/upload）
- `contracts_download_file`（GET /api/contracts/{id}/file）

### 4.1 `server_info`

无参数。

### 4.2 `set_access_token`

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `access_token` | string | 是 | - | JWT 访问令牌 |

### 4.3 `clear_access_token`

无参数。

### 4.4 `auth_login`

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `email` | string | 是 | - | 登录邮箱 |
| `password` | string | 是 | - | 登录密码 |
| `totp_code` | string \| null | 否 | `null` | 双因子验证码 |
| `turnstile_token` | string \| null | 否 | `null` | Turnstile 验证 token |
| `persist_access_token` | boolean | 否 | `true` | 是否把返回的 accessToken 保存到运行时 |

### 4.5 `auth_refresh`

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `refresh_token` | string | 是 | - | 刷新令牌 |
| `persist_access_token` | boolean | 否 | `true` | 是否把返回的 accessToken 保存到运行时 |

### 4.6 `auth_login_from_env`

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `persist_access_token` | boolean | 否 | `true` | 是否把返回的 accessToken 保存到运行时 |
| `totp_code` | string \| null | 否 | `null` | 双因子验证码 |
| `turnstile_token` | string \| null | 否 | `null` | Turnstile 验证 token |

### 4.7 `users_list`

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `page` | integer | 否 | `1` | 页码 |
| `limit` | integer | 否 | `20` | 每页数量 |
| `search` | string \| null | 否 | `null` | 搜索关键词 |
| `status` | string \| null | 否 | `null` | 用户状态筛选 |
| `access_token` | string \| null | 否 | `null` | 显式传入 JWT（可覆盖运行时 token） |

### 4.8 `customers_list`

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `page` | integer | 否 | `1` | 页码 |
| `limit` | integer | 否 | `20` | 每页数量 |
| `search` | string \| null | 否 | `null` | 搜索关键词 |
| `status` | string \| null | 否 | `null` | 客户状态筛选 |
| `level` | string \| null | 否 | `null` | 客户等级筛选 |
| `access_token` | string \| null | 否 | `null` | 显式传入 JWT |

### 4.9 `contracts_list`

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `page` | integer | 否 | `1` | 页码 |
| `limit` | integer | 否 | `20` | 每页数量 |
| `contract_type` | string \| null | 否 | `null` | 合同类型（对应 API 的 `type`） |
| `status` | string \| null | 否 | `null` | 合同状态 |
| `customer_id` | integer \| null | 否 | `null` | 客户 ID |
| `search` | string \| null | 否 | `null` | 搜索关键词 |
| `access_token` | string \| null | 否 | `null` | 显式传入 JWT |

### 4.10 `quotes_list`

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `page` | integer | 否 | `1` | 页码 |
| `limit` | integer | 否 | `20` | 每页数量 |
| `status` | string \| null | 否 | `null` | 报价状态 |
| `customer_id` | integer \| null | 否 | `null` | 客户 ID |
| `search` | string \| null | 否 | `null` | 搜索关键词 |
| `access_token` | string \| null | 否 | `null` | 显式传入 JWT |

### 4.11 `products_list`

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `access_token` | string \| null | 否 | `null` | 显式传入 JWT |

### 4.12 `dashboard_summary`

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `access_token` | string \| null | 否 | `null` | 显式传入 JWT |

### 4.13 `usage_overview`

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `account_id` | string \| null | 否 | `null` | Cloudflare accountId（可逗号分隔） |
| `zone_id` | string \| null | 否 | `null` | Zone ID |
| `domain` | string \| null | 否 | `null` | 域名 |
| `from_date` | string \| null | 否 | `null` | 开始日期时间（对应 API `from`） |
| `to_date` | string \| null | 否 | `null` | 结束日期时间（对应 API `to`） |
| `refresh` | boolean | 否 | `false` | 是否强制刷新缓存 |
| `access_token` | string \| null | 否 | `null` | 显式传入 JWT |

### 4.14 `notifications_list`

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `unread` | boolean \| null | 否 | `null` | 是否仅未读 |
| `limit` | integer \| null | 否 | `20` | 返回数量 |
| `access_token` | string \| null | 否 | `null` | 显式传入 JWT |

### 4.15 `trigger_notifications_cron`

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `organization_id` | integer \| null | 条件必填 | `null` | 当传 `cron_secret` 时必填 |
| `force` | boolean | 否 | `false` | 强制触发评估 |
| `cron_secret` | string \| null | 否 | `null` | 通过 `x-cron-secret` 鉴权 |
| `access_token` | string \| null | 否 | `null` | JWT 鉴权（与 cron_secret 二选一或都传） |

### 4.16 `global_search`

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `q` | string | 是 | - | 全局搜索关键词 |
| `access_token` | string \| null | 否 | `null` | 显式传入 JWT |

## 5. 推荐调用顺序

1. `server_info`：检查服务连通和配置。
2. `auth_login` 或 `auth_login_from_env`：登录并持久化 accessToken。
3. 业务工具调用：`customers_list` / `contracts_list` / `usage_overview` 等。
4. 如 token 过期：`auth_refresh`。
5. 会话结束可选：`clear_access_token`。

## 6. 看不到工具时的排查

1. `mcp.json` 里必须是 `command` + `args` 分离写法。
2. 使用绝对路径（Python 和 main.py 都写绝对路径）。
3. 修改配置后，重启 MCP Client 进程（不是仅刷新页面）。
4. 删除旧的同名 server 配置，避免客户端缓存了旧进程。
5. 若客户端支持日志，检查是否出现 `Failed to parse MCP message`、`invalid json-rpc` 之类错误。

已确认本项目服务端当前实际注册 16 个工具：
`server_info`, `set_access_token`, `clear_access_token`, `auth_login`, `auth_login_from_env`, `auth_refresh`, `users_list`, `customers_list`, `contracts_list`, `quotes_list`, `products_list`, `dashboard_summary`, `usage_overview`, `notifications_list`, `trigger_notifications_cron`, `global_search`。
