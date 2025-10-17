# Python 脚本服务器需求文档

> 基于现有 `python_server/@需求描述.rm` 的正式化需求说明，用于在 Linux 环境部署一个可通过 HTTP API 对外提供脚本/函数执行能力的开源服务。

## 1. 背景与目标
- 背景：需要在单机 Linux 环境快速搭建一个“Python 脚本执行器 + 管理控制台”，对外暴露 RESTful API，支持在线管理脚本与动态路由，将脚本函数以 HTTP 形式开放调用。
- 目标（SMART）：
  - S（具体）：提供脚本管理、路由管理、脚本执行、API 接口与前端 UI；信息级结构化日志、跨域、可观测性与基本鉴权可选。
  - M（可度量）：核心 API 成功率≥99%；P95 同步执行延迟 < 300ms（脚本自身执行时间除外）；日志完整率 100%；覆盖≥20 个端到端用例。
  - A（可实现）：采用 Python（优先 Flask 以对齐需求文件，亦可兼容 FastAPI 实现），文件系统存储，无数据库即可运行。
  - R（相关）：用于快速为外部系统提供 Python 处理与业务胶水能力，支撑脚本原型、数据转换与服务封装。
  - T（时限）：V0 两天内最小可用；V1 一周内完善非功能项与监控；V2 两周内补全版本控制与权限。

## 2. 范围与不在范围
- 在范围：
  - 脚本管理（增删改查、模板）、路由管理（动态增删改、启停）、脚本执行（JSON 入参、进程内执行、错误捕获、耗时统计）、REST API、CORS、日志、简单 UI。
- 不在范围（V0）：
  - 多租户与复杂权限体系、容器编排、分布式执行、强隔离沙箱（可在 V2+ 规划）。

## 3. 术语
- 脚本（Script）：存放于服务器文件系统的 `.py` 文件，包含一个或多个可执行入口函数。
- 路由（Route）：HTTP 路径与脚本及其入口函数的映射配置信息，含方法、状态等。

## 4. 总体架构
- 后端：Flask（轻量）
  - 动态路由注册：运行期加载/更新路由映射
  - 脚本引擎：受控 `exec` 加载模块并调用入口函数（安全注意事项见 §10）
  - 文件系统：脚本文件；SQLite：脚本与路由元数据
- 前端：HTML5 + Bootstrap + CodeMirror（脚本编辑器）
- 接口：RESTful + CORS
- 可观测：结构化 info 日志、健康检查 `/healthz`、可选 `/metrics`（Prometheus）

## 5. 功能性需求
### 5.1 脚本管理
- 创建脚本：空白、基本模板、**高级模板**、GET 模板、POST 模板
- 编辑脚本：在线编辑（语法高亮、自动缩进、保存）
- 删除脚本：从文件系统移除
- 测试脚本：界面输入 JSON 参数，执行并展示结果/错误/耗时
- 列表与搜索：按名称/描述搜索；显示描述、创建时间、变更时间（YYYY-MM-DD HH:MM:SS）

模板建议（示例字段）：
- 空白：最小结构
- 基本模板：内置日志与入口函数
- 高级模板：参数校验、错误处理、返回规范
- GET/POST 模板：适配不同 HTTP 语义

### 5.2 路由管理
- 新增路由：指定 `path`、`methods`、关联 `script` 与 `entry`（入口函数名）
- 编辑路由：修改路径、方法、脚本、状态（active）
- 删除路由：彻底移除
- 启用/禁用：切换可用性
- 测试 API 端点：在线发起请求并查看响应
- 搜索：按路径、脚本、方法

### 5.3 脚本执行
- JSON 参数传递：入参以 JSON 体传入，映射到函数参数（字典）
- 进程内执行：同解释器内加载运行，避免 IPC 开销（V1 可扩展多进程池）
- 错误处理：捕获异常，返回标准错误结构，保留堆栈摘要
- 耗时统计：记录函数执行毫秒级耗时

### 5.4 API 接口
- 遵循 REST 设计；支持 GET/POST/PUT/DELETE；返回统一响应结构
- 动态路由可在运行时增删改，变更即时生效
- CORS：支持允许来源、方法与头配置

### 5.5 用户界面
- 脚本列表/编辑器（CodeMirror）/测试面板
- 路由列表/新增编辑页/测试面板
- 操作提示与错误反馈
- 完全中文化界面

## 6. 非功能性需求
- 性能：
  - 同步短任务（<200ms 业务逻辑）P95 API 延迟 < 300ms（不含脚本计算时间）
  - 并发能力：单实例 200 RPS 基线（依据硬件可调）
- 可用性：
  - API 成功率≥99%；错误有可诊断信息
  - 健康检查 `/healthz` 返回运行状态
- 可维护性：文件化配置、模块化代码、清晰目录结构
- 安全：详见 §10
- 兼容性：Linux 优先，提供最小依赖安装与启动脚本

## 7. 数据结构
### 7.1 脚本（Script）`/api/scripts` 列表与详情返回（节选）
```json
{
  "name": "script_name.py",
  "entry": "main",
  "description": "示例脚本",
  "size": 1024,
  "created_at": 1625097600,
  "created_at_fmt": "2021-07-01 00:00:00",
  "updated_at": 1625184000,
  "updated_at_fmt": "2021-07-02 00:00:00"
}
```
### 7.2 路由（Route）
 路由（Route）
```json
{
  "id": "unique_id",
  "path": "/example/path",
  "script": "script_name.py",
  "entry": "main",
  "methods": ["GET", "POST"],
  "active": true
}
```

## 8. API 规范
- 统一响应：
```json
{
  "code": 0,
  "message": "OK",
  "request_id": "2025-10-16-xxxx",
  "data": {}
}
```
- 错误响应：
```json
{
  "code": 40001,
  "message": "ValidationError: missing field 'a'",
  "request_id": "2025-10-16-xxxx",
  "details": {"field": "a"}
}
```

### 8.1 脚本管理
- GET `/api/scripts`
  - 查询参数：`q?`（按名称/描述模糊搜索）
- POST `/api/scripts` body: `{name, content?, entry?, description?}`
- GET `/api/scripts/{name}`
- PUT `/api/scripts/{name}` body: `{content?, entry?, description?}`
- DELETE `/api/scripts/{name}`
- POST `/api/scripts/{name}:test` body: `{params:{...}, entry?}`

### 8.2 路由管理
- GET `/api/routes`
- POST `/api/routes` body: `{path, script, entry, methods, active}`
- PUT `/api/routes/{id}`
- DELETE `/api/routes/{id}`
- POST `/api/routes/{id}:toggle` body: `{active:true|false}`

### 8.3 执行调用
- 同步执行（按路由路径映射）：
  - POST `{path}` body: `{params:{...}}`
  - 返回：`{"result": any, "duration_ms": 5, "request_id": "..."}`
- 通用执行入口（不依赖路由）：
  - POST `/api/invoke` body: `{script, entry, params}`

## 9. 日志与可观测性（info 级结构化）
- 日志内容：时间、`request_id`、操作类型（create/update/invoke）、脚本/函数、入参摘要（截断）、耗时、状态、错误摘要（含异常类与栈顶信息）、调用来源 IP。
- 输出：控制台 + 滚动文件；JSON 行日志便于采集。
- 追踪：为每次请求生成 `request_id`，贯穿调用链。
- 指标（可选）：`/metrics` 暴露 QPS、错误率、P95/P99、执行耗时直方图。

## 10. 安全要求
- 鉴权（可选）：API Key（请求头 `X-API-Key`），支持白名单模式。
- CORS：可配置允许来源、方法、头。
- 速率限制（可选）：按 IP/Key 限流。
- 代码执行安全：
  - 限制可用内置与模块白名单；禁止危险模块（如 `os.system`）在模板中直接示例。
  - 资源配额（可选）：执行超时、内存上限；必要时采用子进程沙箱执行。

## 11. 配置与存储
- 存储：
  - 脚本文件：存放于 `scripts/` 目录，仅脚本源代码写入文件
  - 元数据：全部采用 SQLite（`db_path` 指定，默认 `python_server/data.db`），包含脚本（名称/描述/入口/创建时间/变更时间）与路由（路径/方法/脚本/入口/状态/时间）
- 配置文件：`config.yaml`（端口、CORS、鉴权、脚本目录、`db_path`）。

## 12. 部署与运行（Linux）
- 依赖安装：
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install flask python-dotenv gunicorn
```
- 本地启动（开发）：
```bash
export FLASK_APP=server.app:app
flask run --host 0.0.0.0 --port 8080
```
- 生产启动（示例）：
```bash
. .venv/bin/activate
gunicorn -w 4 -b 0.0.0.0:8080 server.app:app
```

## 13. 验收标准
- 功能用例：脚本/路由 CRUD、执行成功/失败、CORS、生效/禁用切换、统一错误码、日志完整。
- 性能：基线并发压测达标；日志对齐请求数。
- 安全：开启 API Key 后，未携带 Key 请求被拒绝；跨域策略生效。

## 14. 里程碑
- V0：后端 API 与文件存储、基础 UI、同步执行、日志、CORS、健康检查。
- V1：模板完善、搜索、滚动日志、可选 `/metrics`、API Key、限流。
- V2：脚本版本控制、回滚、子进程沙箱与资源配额、路由审计。

## 15. 示例调用
- 创建脚本：
```bash
curl -X POST http://localhost:8080/api/scripts \
  -H "Content-Type: application/json" \
  -d '{"name":"hello.py","entry":"main","description":"打招呼","content":"def main(params):
    return {"message": "hi"}"}'
```
- 绑定路由：
```bash
curl -X POST http://localhost:8080/api/routes \
  -H "Content-Type: application/json" \
  -d '{"path":"/invoke/hello","script":"hello.py","entry":"main","methods":["POST"],"active":true}'
```
- 执行：
```bash
curl -X POST http://localhost:8080/invoke/hello \
  -H "Content-Type: application/json" \
  -d '{"params":{"name":"world"}}'
```

## 16. 风险与应对
- 任意代码执行风险：采用白名单与模板规范，推荐子进程沙箱 + 资源限制。
- 长耗时任务：后续引入队列（Celery）或 Ray Serve；提供异步任务接口。
- 文件并发写入：对脚本/路由写操作加文件锁；变更触发热加载。

## 17. 变更记录
- v0.1：首版需求文档，覆盖功能/非功能、API、日志、安全、部署。
- v0.2：脚本与路由元数据改为 SQLite 存储；脚本列表支持搜索与显示描述、创建/变更时间（YYYY-MM-DD HH:MM:SS）；API 新增 `description` 字段与 `q` 查询参数。
