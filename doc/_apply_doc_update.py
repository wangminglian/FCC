import io, os, re
p = r'doc\\python脚本服务器需求文档.md'
with io.open(p, 'r', encoding='utf-8') as f:
    c = f.read()
# 4.总体架构
c = c.replace('文件系统：管理脚本与路由配置（JSON/YAML）','文件系统：脚本文件；SQLite：脚本与路由元数据')
# 5.1 列表与搜索
c = c.replace('列表与搜索：按名称、大小、修改时间、内容关键字','列表与搜索：按名称/描述搜索；显示描述、创建时间、变更时间（YYYY-MM-DD HH:MM:SS）')
# 7.1 脚本结构
c = re.sub(r"### 7.1 脚本（Script）[\s\S]*?```","""### 7.1 脚本（Script）`/api/scripts` 列表与详情返回（节选）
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
```""", c)
# 8.1 脚本管理
c = re.sub(r"### 8.1 脚本管理[\s\S]*?### 8.2","""### 8.1 脚本管理
- GET `/api/scripts`
  - 查询参数：`q?`（按名称/描述模糊搜索）
- POST `/api/scripts` body: `{name, content?, entry?, description?}`
- GET `/api/scripts/{name}`
- PUT `/api/scripts/{name}` body: `{content?, entry?, description?}`
- DELETE `/api/scripts/{name}`
- POST `/api/scripts/{name}:test` body: `{params:{...}, entry?}`

### 8.2 路由管理""", c)
# 11 配置与存储
c = re.sub(r"## 11\. 配置与存储[\s\S]*?## 12","""## 11. 配置与存储
- 存储：
  - 脚本文件：存放于 `scripts/` 目录，仅脚本源代码写入文件
  - 元数据：全部采用 SQLite（`db_path` 指定，默认 `python_server/data.db`），包含脚本（名称/描述/入口/创建时间/变更时间）与路由（路径/方法/脚本/入口/状态/时间）
- 配置文件：`config.yaml`（端口、CORS、鉴权、脚本目录、`db_path`）。

## 12. 部署与运行（Linux）""", c)
# 15 示例调用扩充描述
c = re.sub(r"## 15\. 示例调用[\s\S]*?## 16","""## 15. 示例调用
- 创建脚本：
```bash
curl -X POST http://localhost:8080/api/scripts \\
  -H "Content-Type: application/json" \\
  -d '{"name":"hello.py","entry":"main","description":"打招呼","content":"def main(params):\n    return {\"message\": \"hi\"}"}'
```
- 绑定路由：
```bash
curl -X POST http://localhost:8080/api/routes \\
  -H "Content-Type: application/json" \\
  -d '{"path":"/invoke/hello","script":"hello.py","entry":"main","methods":["POST"],"active":true}'
```
- 执行：
```bash
curl -X POST http://localhost:8080/invoke/hello \\
  -H "Content-Type: application/json" \\
  -d '{"params":{"name":"world"}}'
```

## 16. 风险与应对""", c)
# 17 变更记录
c = re.sub(r"## 17\. 变更记录[\s\S]*$","""## 17. 变更记录
- v0.1：首版需求文档，覆盖功能/非功能、API、日志、安全、部署。
- v0.2：脚本与路由元数据改为 SQLite 存储；脚本列表支持搜索与显示描述、创建/变更时间（YYYY-MM-DD HH:MM:SS）；API 新增 `description` 字段与 `q` 查询参数。
""", c)
with io.open(p, 'w', encoding='utf-8') as f:
    f.write(c)
print('UPDATED')
