# Cloudflare 运营中心 · API 接口文档

本文件汇总平台后端全部 REST API 接口，基于 `src/app/api/` 下的 Next.js Route Handlers 自动梳理生成。

## 通用约定

### 基础地址

- 开发环境：`http://localhost:3000`
- 生产环境：见部署配置（`APP_URL`）

所有接口均以 `/api` 为前缀。

### 认证方式

除登录/登出/刷新令牌等公开接口外，所有接口都需要携带 JWT 访问令牌：

```
Authorization: Bearer <accessToken>
```

- 令牌通过 `POST /api/auth/login` 获取，有效期由 `JWT_EXPIRES_IN` 控制（默认 24h）。
- 令牌过期后用 `POST /api/auth/refresh` 换取新令牌。
- 部分内部调度接口（如 `POST /api/notifications/cron`）支持通过请求头 `x-cron-secret` 鉴权，供 Cron Worker 调用。

### 权限模型

- 采用 RBAC，通过 `hasPermission(userId, '<权限标识>')` 校验；部分接口按角色 `hasRole('super_admin' | 'ops')` 判定。
- `super_admin`（超级管理员）默认拥有全部权限。
- 销售（sales）等角色存在行级数据隔离：只能访问自己负责的客户及其关联合同/报价。

### 通用响应格式

成功响应通常为：

```jsonc
{ "data": <对象或数组> }
// 列表接口附带分页
{ "data": [...], "pagination": { "page": 1, "limit": 20, "total": 100, "totalPages": 5 } }
```

错误响应：

```jsonc
{ "error": "错误描述", "message": "可选的详细信息" }
```

### 通用状态码

| 状态码 | 含义 |
| --- | --- |
| 200 | 成功 |
| 201 | 创建成功 |
| 400 | 请求参数错误 |
| 401 | 未登录或令牌无效 |
| 403 | 已登录但无权限 |
| 404 | 资源不存在 |
| 409 | 资源冲突（如唯一约束、存在业务关联） |
| 423 | 账号被锁定 |
| 500 | 服务器内部错误 |
| 502 | 上游服务（Cloudflare / AI）调用失败 |

---

## 目录

1. [认证 Auth](#认证-auth)
2. [用户 Users](#用户-users)
3. [角色与权限 Roles & Permissions](#角色与权限-roles--permissions)
4. [客户 Customers](#客户-customers)
5. [合同 Contracts](#合同-contracts)
6. [合同审批 Contract Approvals](#合同审批-contract-approvals)
7. [报价 Quotes](#报价-quotes)
8. [报价计算与 AI Quote Calc & AI](#报价计算与-ai-quote-calc--ai)
9. [报价审批 Quote Approvals](#报价审批-quote-approvals)
10. [产品与价格 Products & Prices](#产品与价格-products--prices)
11. [基础数据 分类/地域/计费单位](#基础数据-分类地域计费单位)
12. [AI 助手 AI](#ai-助手-ai)
13. [通知中心 Notifications](#通知中心-notifications)
14. [告警 Alerts](#告警-alerts)
15. [审批流 Approvals](#审批流-approvals)
16. [用量分析 Usage & GraphQL Analytics](#用量分析-usage--graphql-analytics)
17. [Token 管理](#token-管理)
18. [仪表盘 / 审计日志 / 搜索 / 设置](#仪表盘--审计日志--搜索--设置)

---

## 认证 Auth

### POST /api/auth/login
- 用途：用户登录，支持密码与 TOTP 双因子验证
- 鉴权：公开
- 权限：无
- 请求体：`{ email: string(必填), password: string(必填), totpCode?: string, turnstileToken?: string }`
- 响应：`{ accessToken, refreshToken, user: { id, email, name, role, isSuperAdmin, ... } }`
- 状态码：400 缺参 / 401 凭据错误或需要 TOTP / 403 账号禁用 / 423 账号锁定

### POST /api/auth/logout
- 用途：登出并撤销刷新令牌
- 鉴权：公开
- 权限：无
- 请求体：`{ refreshToken?: string }`
- 响应：`{ message: 'Logged out successfully' }`

### POST /api/auth/refresh
- 用途：用刷新令牌换取新的访问令牌与刷新令牌
- 鉴权：公开（依赖 refreshToken）
- 权限：无
- 请求体：`{ refreshToken: string(必填) }`
- 响应：`{ accessToken, refreshToken }`
- 状态码：400 缺令牌 / 401 令牌无效、已撤销或过期

---

## 用户 Users

### GET /api/users
- 用途：分页获取用户列表，支持搜索与状态筛选
- 权限：`user.view` 或 `customer.create`
- 查询参数：`page`(默认1)、`limit`(默认20)、`search?`、`status?`
- 响应：`{ data: User[], pagination }`

### POST /api/users
- 用途：创建新用户并分配初始角色
- 权限：`user.assign_role`
- 请求体：`{ email(必填), password(必填), name(必填), phone?, roleIds?: number[] }`
- 响应：`{ data: newUser }`（201）
- 状态码：400 格式错误/超管限额 / 409 邮箱已存在

### GET /api/users/{id}
- 用途：获取指定用户详情及其角色
- 权限：本人 或 `user.view`
- 路径参数：`id`
- 响应：`{ data: { ...userInfo, roles: [] } }`

### PUT /api/users/{id}
- 用途：更新用户信息（姓名、电话、状态、密码）
- 权限：本人 或 `user.assign_role`（修改 status 必须有管理权限）
- 请求体：`{ name?, phone?, status?, password? }`
- 响应：`{ data: updatedUser }`
- 状态码：400 无更新内容 / 404 用户不存在

### DELETE /api/users/{id}
- 用途：删除用户（执行前检查关联约束并解除引用）
- 权限：`user.delete`
- 响应：`{ message: 'User deleted successfully' }`
- 状态码：403 禁止删除自己或管理员 / 409 存在不可清除的业务关联

### GET /api/users/{id}/roles
- 用途：获取指定用户的角色列表
- 权限：`user.view`
- 响应：`{ data: Array<{ id, roleId, roleName, roleSlug }> }`

### PUT /api/users/{id}/roles
- 用途：全量更新用户的角色分配
- 权限：`user.assign_role`
- 请求体：`{ roleIds: number[](必填) }`
- 响应：`{ success: true }`
- 状态码：400 参数错误/超管限额

### GET /api/users/{id}/permissions
- 用途：获取用户最终权限标识集（合并角色权限）
- 权限：本人 或 `user.assign_role`
- 响应：`{ permissions: string[], isSuperAdmin: boolean }`

---

## 角色与权限 Roles & Permissions

### GET /api/roles
- 用途：获取组织内所有角色及其权限标识
- 权限：`user.view`
- 响应：`{ data: RoleWithPermissions[] }`

### POST /api/roles
- 用途：创建自定义角色
- 权限：`user.assign_role`
- 请求体：`{ name(必填), slug(必填), description?, permissionIds?: number[] }`
- 状态码：400 名称/Slug 缺失、已存在或为系统保留标识

### GET /api/roles/{id}
- 用途：获取角色详情、关联权限及被分配人数
- 权限：`user.view`
- 响应：`{ data: { ...role, permissions: string[], userCount } }`

### PUT /api/roles/{id}
- 用途：更新角色信息与权限列表
- 权限：`user.assign_role`
- 请求体：`{ name?, description?, permissionIds? }`
- 状态码：403 禁止修改系统角色

### DELETE /api/roles/{id}
- 用途：删除自定义角色
- 权限：`user.assign_role`
- 响应：`{ success: true }`
- 状态码：400 仍有用户被分配 / 403 禁止删除系统角色

### GET /api/permissions
- 用途：获取系统定义的全部权限项清单
- 权限：`user.view`
- 响应：`{ data: Permission[] }`

---

## 客户 Customers

### GET /api/customers
- 用途：获取客户列表，支持分页、搜索与多维筛选（含行级数据隔离）
- 权限：`customer.view`（并按 `super_admin`/`customer.view_all`/`customer.view_assigned` 做行级过滤）
- 查询参数：`page`(默认1)、`limit`(默认20)、`search?`、`status?`、`level?`
- 响应：`{ data: Customer[], pagination }`

### POST /api/customers
- 用途：创建新客户（销售创建时自动绑定 salesOwnerId）
- 权限：`customer.create`
- 请求体：`{ companyName(必填), contactName(必填), email(必填), alias?, phone?, country?, timezone?, website?, industry?, companySize?, notes?, opportunityRegion?, opportunityCategory?, cfAccounts?[], cfPlanType?, pmUserIds?[], architectUserIds?[], customerLevel?, followupStatus?, salesOwnerId? }`
- 响应：`{ data: customer }`（201）

### GET /api/customers/{id}
- 用途：获取指定客户详情（含销售/技术支持人员姓名）
- 权限：需登录，满足组织隔离逻辑
- 响应：`{ data: customer }`

### PUT /api/customers/{id}
- 用途：更新客户信息
- 权限：`customer.edit`（销售不可修改销售经理/项目经理/架构师字段）
- 请求体：可更新字段如 `companyName, alias, contactName, email, followupStatus, salesOwnerId(仅非销售可改)` 等
- 状态码：400 无更新内容 / 403 权限受限

### DELETE /api/customers/{id}
- 用途：删除客户（运营/超管直接软删除，销售发起审批申请）
- 权限：`customer.delete`
- 请求体：`{ reason?: string }`
- 响应：`{ message }`（销售返回 `approval`）
- 状态码：409 存在关联合同或报价单时禁止删除

### GET /api/customers/accounts
- 用途：获取所有已配置 Cloudflare 账号的客户列表
- 权限：`customer.view`
- 查询参数：`search?`
- 响应：`{ data: Array<{ id, companyName, accounts }> }`

---

## 合同 Contracts

### GET /api/contracts
- 用途：获取合同列表，支持多条件筛选及即将到期提醒
- 权限：`contract.view`（销售仅查看自己负责客户的合同）
- 查询参数：`page`、`limit`、`type`(customer/cost)、`status`、`customerId`、`search`
- 响应：`{ data: Contract[], pagination, expiringCount }`（expiringCount = 30 天内到期数）

### POST /api/contracts
- 用途：创建合同（按角色决定直接生效或进入审批流）
- 权限：`contract.create`（销售仅能为自己客户创建且需审批）
- 请求体：`{ type(必填), contractNo(必填), customerId(必填), signedDate(必填), expiryDate(必填), amount(必填), fileKey(必填), fileName(必填), currency?, autoRenew?, quoteId?, cooperationCategory?, reason? }`
- 响应：`{ data: contract }`（201）
- 状态码：400 编号重复或必填缺失 / 403 销售越权创建

### GET /api/contracts/{id}
- 用途：获取合同详情
- 权限：`contract.view`（内部 `canAccessContract` 判定数据权限）
- 响应：`{ data: { ...contract, customerName, quoteNo, uploadedByName } }`

### PUT /api/contracts/{id}
- 用途：编辑已存在的合同（通常限运营/超管）
- 权限：`contract.edit`
- 请求体：支持 `type, amount, expiryDate, status, fileKey` 等
- 响应：`{ data: contract }`

### DELETE /api/contracts/{id}
- 用途：软删除合同并停止关联状态
- 权限：`contract.delete`
- 响应：`{ success: true }`

### GET /api/contracts/{id}/file
- 用途：下载或在线预览合同附件（PDF）
- 权限：`contract.view`（满足行级数据权限）
- 响应：PDF 文件流，`Content-Disposition: inline`
- 状态码：403 越权访问 / 404 合同或文件不存在

### POST /api/contracts/{id}/summary
- 用途：调用 AI 对已上传合同进行文本提取并生成摘要
- 权限：`ai.use`
- 响应：`{ data: { summary, aiSummaryAt, extractMethod } }`
- 状态码：500 模型调用异常

### POST /api/contracts/extract-info
- 用途：上传合同时预览/提取 PDF 关键信息（编号、起止日期、金额等）
- 权限：`ai.use`
- 请求体：`{ fileKey: string(必填) }`（指向已上传的临时文件）
- 响应：`{ data: <识别字段> }`
- 状态码：502 AI 解析失败

### POST /api/contracts/upload
- 用途：上传合同 PDF 到云存储
- 权限：`contract.upload`
- 请求体：`multipart/form-data`，`file` 字段（PDF，最大 20MB）
- 响应：`{ data: { fileKey, fileName, fileSize } }`
- 状态码：400 格式不支持或过大

---

## 合同审批 Contract Approvals

### GET /api/contract-approvals
- 用途：获取合同审批待办/记录列表
- 权限：角色 `ops` 或 `super_admin`
- 查询参数：`status?`（pending/approved/rejected，默认 pending）
- 响应：`{ data: Approval[] }`（含合同概览与申请人姓名）

### PUT /api/contract-approvals/{id}
- 用途：执行合同审批（通过/拒绝）
- 权限：角色 `ops` 或 `super_admin`
- 请求体：`{ status: 'approved'|'rejected'(必填), reviewComment? }`
- 响应：`{ data: approval }`
- 状态码：400 状态无效

---

## 报价 Quotes

### GET /api/quotes
- 用途：获取报价单分页列表，支持状态、客户、搜索过滤
- 权限：`quote.view`
- 查询参数：`page`(默认1)、`limit`(默认20)、`status?`、`customerId?`、`search?`
- 响应：`{ data: Quote[], pagination }`

### POST /api/quotes
- 用途：创建报价单并提交审批
- 权限：`quote.create`
- 请求体：`{ customerId(必填), items[](必填), industry?, region?, isChinaScenario?, discount?, billingPeriod?, currency?, notes?, complianceNotes?, source? }`
- 响应：`{ data: quote }`（201）
- 状态码：400 参数缺失/币种不一致/超额

### GET /api/quotes/{id}
- 用途：获取单个报价单及其明细
- 权限：`quote.view`
- 响应：`{ data: Quote & { items: QuoteItem[] } }`

### PUT /api/quotes/{id}
- 用途：修改报价单，若已被拒绝或已通过则触发重新审批
- 权限：`quote.edit`
- 请求体：`{ customerId?, industry?, region?, isChinaScenario?, discount?, billingPeriod?, currency?, notes?, items?, complianceNotes?, reason? }`
- 状态码：400 状态不可修改/币种冲突

### DELETE /api/quotes/{id}
- 用途：删除报价单（待审批可直删，已通过需申请审批，运营可直删）
- 权限：`quote.edit` 或 `approval.action`（直删）
- 响应：`{ data: { id }, message?, approvalId? }`
- 状态码：400 状态不支持删除

> 说明：`quotes/route.ts` 中另有一个非标准导出 `POST_BIND_CONTRACTS`（绑定合同 ID 到报价单，权限角色 `ops`），它不是标准 HTTP 路由，仅作为内部函数被引用。

---

## 报价计算与 AI Quote Calc & AI

### GET /api/quote-calculate
- 用途：单个产品的价格区间匹配与建议价计算
- 权限：`quote.view`
- 查询参数：`productId(必填)`、`quantity(必填)`、`region?`
- 响应：`{ data: { product, region, quantity, matchedTier, suggestedMonthlyFee, suggestedOveragePrice, suggestedMinPrice, suggestedStandardPrice, currency, complianceNotes } }`
- 状态码：404 无匹配价格

### POST /api/quote-calculate
- 用途：批量计算多个产品的报价方案与合规性校验
- 权限：`quote.create`
- 请求体：`{ customerId(必填), items[](必填: { productId, region, quantity, billingUnit, billingPeriod }), industry?, companySize?, region?, isChinaScenario? }`
- 响应：`{ data: { items[], unmatched[], currencyConflict, totalMonthlyFee, totalMinPrice, totalStandardPrice, complianceNotes } }`

### POST /api/quote-ai
- 用途：基于选定产品与历史合同 AI 摘要生成参考报价
- 权限：`quote.create` 且 `ai.use`
- 请求体：`{ items[](必填: { productId, region, quantity }), customerId?, region? }`
- 响应：`{ data: { items[], totalMonthlyFee, totalQuarterly, totalYearly, summary } }`
- 状态码：400 未选产品/无参考合同 / 502 AI 异常

---

## 报价审批 Quote Approvals

### GET /api/quote-approvals
- 用途：获取报价单审批申请列表
- 权限：角色 `ops`
- 查询参数：`status?`（pending/approved/rejected，默认 pending）
- 响应：`{ data: Approval[] }`

### POST /api/quote-approvals
- 用途：手动发起报价单审批申请
- 权限：需登录
- 请求体：`{ quoteId(必填), action(必填), reason? }`
- 响应：`{ data: approval }`（201）

### PUT /api/quote-approvals/{id}
- 用途：运营人员审批报价申请（通过/拒绝）
- 权限：角色 `ops`
- 请求体：`{ status: 'approved'|'rejected'(必填), reviewComment? }`
- 状态码：400 参数错误/已处理

---

## 产品与价格 Products & Prices

### GET /api/products
- 用途：获取所有产品定义
- 权限：`product.view`
- 响应：`{ data: Product[] }`

### POST /api/products
- 用途：创建新产品定义
- 权限：`product.manage`
- 请求体：`{ name(必填), category(必填), billingUnit(必填), description?, sortOrder? }`
- 响应：`{ data: product }`（201）

### PUT /api/products/{id}
- 用途：更新产品定义
- 权限：`product.manage`
- 请求体：`{ name?, category?, description?, billingUnit?, sortOrder? }`

### DELETE /api/products/{id}
- 用途：删除产品定义
- 权限：`product.manage`
- 响应：`{ success: true }`

### GET /api/product-prices
- 用途：获取产品基准价格列表，支持按产品/地域过滤
- 权限：`product.manage`
- 查询参数：`productId?`、`region?`
- 响应：`{ data: ProductPrice[] }`

### POST /api/product-prices
- 用途：为产品设定不同地域的价格档位
- 权限：`product.manage`
- 请求体：`{ productId(必填), region(必填), monthlyFee(必填), overagePrice(必填), tierMin?, currency?, notes?, sortOrder? }`
- 响应：`{ data: productPrice }`（201）

### PUT /api/product-prices/{id}
- 用途：更新价格档位
- 权限：`product.manage`
- 请求体：`{ region?, tierMin?, monthlyFee?, currency?, overagePrice?, notes?, sortOrder? }`

### DELETE /api/product-prices/{id}
- 用途：删除价格设置
- 权限：`product.manage`
- 响应：`{ success: true }`

---

## 基础数据 分类/地域/计费单位

### GET /api/categories
- 用途：获取产品分类列表
- 权限：`product.view`
- 响应：`{ data: Category[] }`

### POST /api/categories
- 用途：创建产品分类
- 权限：`product.manage`
- 请求体：`{ name(必填), code(必填), description?, sortOrder? }`

### PUT /api/categories/{id}
- 用途：更新产品分类
- 权限：`product.manage`

### DELETE /api/categories/{id}
- 用途：删除产品分类
- 权限：`product.manage`

### GET /api/regions
- 用途：获取服务地域列表
- 权限：`product.view`
- 响应：`{ data: Region[] }`

### POST /api/regions
- 用途：创建新地域
- 权限：`product.manage`
- 请求体：`{ name(必填), code(必填), description?, sortOrder? }`

### PUT /api/regions/{id}
- 用途：更新地域
- 权限：`product.manage`

### DELETE /api/regions/{id}
- 用途：删除地域
- 权限：`product.manage`

### GET /api/billing-units
- 用途：获取计费单位（如 traffic_tb、seat 等）
- 权限：`product.view`

### POST /api/billing-units
- 用途：创建计费单位
- 权限：`product.manage`
- 请求体：`{ name(必填), code(必填), description?, sortOrder? }`

### PUT /api/billing-units/{id}
- 用途：更新计费单位
- 权限：`product.manage`

### DELETE /api/billing-units/{id}
- 用途：删除计费单位
- 权限：`product.manage`

---

## AI 助手 AI

### POST /api/ai/chat
- 用途：在指定会话中发送用户消息并获取 AI 非流式回复
- 权限：`ai.use`
- 请求体：`{ conversationId: number(必填), content: string(必填) }`
- 响应：`{ data: { reply, totalTokens } }`
- 状态码：404 会话不存在 / 500 AI 调用失败

### POST /api/ai/chat/stream
- 用途：以 SSE 流式格式获取 AI 回复及知识库来源
- 权限：`ai.use`
- 请求体：`{ conversationId: number(必填), content: string(必填) }`
- 响应：`text/event-stream`，事件包含 `{ delta }`、`{ sources }`、`{ done: true }`

### GET /api/ai/configs
- 用途：获取当前组织所有 AI 服务配置（apiKey 脱敏）
- 权限：角色 `super_admin`
- 响应：`{ data: Array<{ id, name, baseUrl, apiKey(masked), model, isActive }> }`

### POST /api/ai/configs
- 用途：创建 AI 服务配置
- 权限：角色 `super_admin`
- 请求体：`{ name(必填), baseUrl(必填), apiKey(必填), model(必填), temperature?, maxTokens?, isActive? }`
- 响应：`{ data }`（201）

### PUT /api/ai/configs/{id}
- 用途：更新 AI 服务配置
- 权限：角色 `super_admin`
- 请求体：`{ name?, baseUrl?, apiKey?, model?, temperature?, maxTokens?, isActive? }`

### DELETE /api/ai/configs/{id}
- 用途：删除 AI 服务配置
- 权限：角色 `super_admin`
- 响应：`{ data: { success: true } }`

### POST /api/ai/configs/{id}/test
- 用途：测试 AI 配置连接性与模型响应
- 权限：角色 `super_admin`
- 响应：`{ data: { success, reply, model } }`
- 状态码：400 接口连接失败

### GET /api/ai/conversations
- 用途：获取当前用户的 AI 会话列表
- 权限：`ai.use`
- 查询参数：`type`（chat/knowledge，默认 chat）
- 响应：`{ data: Conversation[] }`

### POST /api/ai/conversations
- 用途：创建新会话
- 权限：`ai.use`
- 请求体：`{ type: 'chat'|'knowledge', title? }`
- 响应：`{ data }`（201）

### GET /api/ai/conversations/{id}
- 用途：获取会话详情及历史消息
- 权限：`ai.use`（必须是会话所有者）
- 响应：`{ data: { conversation, messages[] } }`

### DELETE /api/ai/conversations/{id}
- 用途：删除会话
- 权限：`ai.use`（必须是会话所有者）
- 响应：`{ data: { success: true } }`

### POST /api/ai/opportunity
- 用途：分析客户并结合 Cloudflare API 探测结果进行 AI 商机挖掘
- 权限：`ai.use` 且 `customer.view`（分析非本人客户需 `customer.view_all` 或 `super_admin`）
- 请求体：`{ customerId?, website?, companyName?, industry?, notes? }`
- 响应：`{ data: { analysis, detection: { enabledProducts, warnings }, customer } }`
- 状态码：400 缺少关键输入 / 500 AI 分析失败

### GET /api/ai/prompts
- 用途：获取所有系统及自定义覆盖的 AI 提示词
- 权限：角色 `super_admin`
- 响应：`{ data: Array<{ key, name, description, content, isDefault }> }`

### PUT /api/ai/prompts
- 用途：更新/覆盖特定 AI 系统提示词
- 权限：角色 `super_admin`
- 请求体：`{ key(必填), content(必填) }`

### DELETE /api/ai/prompts
- 用途：删除自定义覆盖，恢复默认提示词
- 权限：角色 `super_admin`
- 查询参数：`key`
- 响应：`{ data: { key, content } }`

### GET /api/ai/usage
- 用途：获取 AI 调用统计（总览、按功能、每日趋势、最近记录）
- 权限：角色 `super_admin`
- 响应：`{ data: { summary, byFeature[], byDay[], recent[] } }`

---

## 通知中心 Notifications

### GET /api/notifications
- 用途：获取当前用户的通知列表及未读总数
- 权限：需登录
- 查询参数：`unread?`(boolean)、`limit?`(默认 20)
- 响应：`{ data: Notification[], unreadCount }`

### DELETE /api/notifications
- 用途：清除当前用户的全部通知
- 权限：需登录
- 响应：`{ success: true }`

### PUT /api/notifications/read
- 用途：将单条或全部通知标记为已读
- 权限：需登录
- 请求体：`{ id?: number, all?: boolean }`
- 响应：`{ success: true }`

### POST /api/notifications/cron
- 用途：触发通知规则评估（供 Cron Worker 或前端「立即检查」）
- 鉴权：请求头 `x-cron-secret`（匹配 `CRON_SECRET`）或 JWT
- 权限：JWT 访问时需 `alert.handle`
- 请求体：`{ organizationId?: number(Cron 模式必填), force?: boolean }`
- 响应：`{ evaluated, triggered, details[] }`
- 状态码：400 缺 organizationId

### GET /api/notifications/rules
- 用途：获取当前组织的通知规则列表
- 权限：`alert.view`
- 响应：`{ data: NotificationRule[] }`

### POST /api/notifications/rules
- 用途：创建通知规则（阈值/报表/突发/审批/合同到期）
- 权限：`alert.handle`
- 请求体：`{ name(必填), ruleType(必填枚举), metric?, threshold?, period?, targetIds?[], config?, scheduleType?, scheduleMinutes? }`
- 响应：`{ data }`（201）

### PUT /api/notifications/rules
- 用途：更新通知规则（含 `enabled` 启用/停用）
- 权限：`alert.handle`
- 请求体：`{ id(必填), name?, ruleType?, metric?, threshold?, targetIds?, config?, enabled? }`
- 状态码：400 缺 id / 404 未找到

### DELETE /api/notifications/rules
- 用途：删除通知规则
- 权限：`alert.handle`
- 查询参数：`id`
- 响应：`{ success: true }`

### GET /api/notifications/targets
- 用途：获取通知接收目标（邮件/飞书/Webhook 等）
- 权限：`alert.view`
- 响应：`{ data: NotificationTarget[] }`

### POST /api/notifications/targets
- 用途：新建通知目标
- 权限：`alert.handle`
- 请求体：`{ name(必填), type(必填枚举), config(必填), enabled? }`

### PUT /api/notifications/targets
- 用途：更新通知目标
- 权限：`alert.handle`
- 请求体：`{ id(必填), name?, type?, config?, enabled? }`

### DELETE /api/notifications/targets
- 用途：删除通知目标
- 权限：`alert.handle`
- 查询参数：`id`
- 响应：`{ success: true }`

### POST /api/notifications/targets/test
- 用途：发送测试消息到指定或临时通知目标
- 权限：`alert.handle`
- 请求体：`{ id }`（已存目标）或 `{ type, config }`（临时测试）
- 响应：`{ success, messageId?, error? }`

### GET /api/notifications/history
- 用途：获取最近 30 天的通知发送流水
- 权限：`notification.view`
- 查询参数：`limit`（最大 500）
- 响应：`{ data: NotificationLog[], total, since }`

---

## 告警 Alerts

### GET /api/alerts
- 用途：分页获取系统告警列表
- 权限：`alert.view`
- 查询参数：`page`、`limit`、`severity?`、`status?`
- 响应：`{ data: Alert[], pagination }`

### PUT /api/alerts
- 用途：处理告警（确认知晓 / 标记已解决）
- 权限：`alert.handle`
- 请求体：`{ alertId(必填), action: 'acknowledge'|'resolve'(必填) }`
- 响应：`{ data: alert }`

---

## 审批流 Approvals

### GET /api/approvals
- 用途：获取审批流列表
- 权限：`approval.view`
- 查询参数：`status?`（pending/approved/rejected）
- 响应：`{ data: ApprovalFlow[] }`

### POST /api/approvals
- 用途：执行审批（通过/拒绝）并触发后续动作（如客户/合同逻辑删除）
- 权限：`approval.action`
- 请求体：`{ approvalId(必填), action: 'approve'|'reject'(必填), reason? }`
- 响应：`{ data: approvalFlow }`

---

## 用量分析 Usage & GraphQL Analytics

### GET /api/usage
- 用途：查询 Cloudflare 请求数与流量用量，集成多层缓存与权限范围过滤
- 权限：`usage.view`
- 查询参数：`accountId`(支持逗号分隔)、`zoneId`、`domain`、`from`、`to`、`refresh`(1)
- 响应：`{ totalRequests, totalBytes, trend[], topAccounts[], topZones[], cached }`
- 状态码：400 缺 Token 或参数错误 / 403 越权查看账号 / 502 CF 查询失败

### DELETE /api/usage
- 用途：清除本组织所有用量统计缓存
- 权限：`usage.view`
- 响应：`{ success: true }`

### POST /api/graphql-analytics
- 用途：转发 GraphQL 请求至 Cloudflare API，处理 Token 解密与使用日志记录
- 权限：`usage.view`
- 请求体：`{ query(必填), variables?, tokenId? 或 manualToken? }`
- 响应：Cloudflare GraphQL 原始响应
- 状态码：400 Query 缺失/Token 无效 / 502 CF 请求失败

### GET /api/graphql-analytics/tokens
- 用途：获取可用于分析的有效 CF Token 列表（脱敏）
- 权限：`token.view`
- 响应：`{ data: Array<{ id, name, cfAccountId, status }> }`

---

## Token 管理

### GET /api/tokens
- 用途：获取 CF Token 列表
- 权限：`token.view`（具备 `token.view_plain` 才可看掩码密文，否则固定 `****`）
- 响应：`{ data: Token[] }`

### POST /api/tokens
- 用途：新增一个加密存储的 Cloudflare API Token
- 权限：`token.manage`
- 请求体：`{ name(必填), token(明文, 必填), cfAccountId? }`
- 响应：`{ data: tokenRecord }`（201）

---

## 仪表盘 / 审计日志 / 搜索 / 设置

### GET /api/dashboard
- 用途：获取仪表盘统计（客户数、合同数、本月报表、待审批数、最近动态等）
- 权限：`dashboard.view`
- 响应：`{ stats, recentAlerts, recentAuditLogs, customerLevelDistribution }`

### GET /api/audit-logs
- 用途：查询操作审计日志（附带用户/客户名称映射）
- 权限：`audit_log.view`
- 查询参数：`page`、`limit`、`module?`、`userId?`、`startDate?`、`endDate?`
- 响应：`{ data: AuditLog[], maps: { users, customers }, pagination }`

### GET /api/search
- 用途：全局搜索客户（名称/联系人/邮箱）、合同（合同号）、报价（报价号）
- 权限：`customer.view` / `contract.view` / `quote.view`（按权限返回对应结果，自动过滤非负责客户）
- 查询参数：`q`
- 响应：`{ data: { customers[], contracts[], quotes[] } }`

### GET /api/settings/cf-token
- 用途：获取系统全局 API Token 的配置元数据
- 权限：角色 `super_admin`
- 响应：`{ exists, lastUpdated, updatedBy }`

### PUT /api/settings/cf-token
- 用途：设置或更新系统全局 API Token
- 权限：角色 `super_admin`
- 请求体：`{ token(必填) }`
- 响应：`{ success: true }`

### POST /api/settings/cf-token
- 用途：测试提供的或已保存的全局 Token 有效性
- 权限：角色 `super_admin`
- 请求体：`{ token? }`（不传则测试已保存的）
- 响应：`{ ok, status?, accountCount, accounts[] }`
- 状态码：400 未配置 Token

---

## 附录：权限标识速查

| 权限标识 | 说明 |
| --- | --- |
| `user.view` / `user.assign_role` / `user.delete` | 用户查看 / 角色分配 / 删除 |
| `customer.view` / `customer.view_all` / `customer.view_assigned` / `customer.create` / `customer.edit` / `customer.delete` | 客户相关（含行级数据范围） |
| `contract.view` / `contract.create` / `contract.edit` / `contract.delete` / `contract.upload` | 合同相关 |
| `quote.view` / `quote.create` / `quote.edit` | 报价相关 |
| `product.view` / `product.manage` | 产品、价格、分类、地域、计费单位 |
| `ai.use` | 使用 AI 功能 |
| `alert.view` / `alert.handle` | 告警与通知规则/目标 |
| `notification.view` | 通知发送记录 |
| `approval.view` / `approval.action` | 审批流 |
| `usage.view` | 用量分析 |
| `token.view` / `token.view_plain` / `token.manage` | CF Token 查看 / 明文 / 管理 |
| `audit_log.view` | 审计日志 |
| `dashboard.view` | 仪表盘 |
| 角色 `super_admin` / `ops` / `sales` | 超级管理员 / 运营 / 销售 |

> 本文档依据源码梳理，若接口实现调整，请同步更新本文件。
