# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 项目概述

FCC是一个基于Flask的Python脚本服务器，提供脚本的在线编辑、管理和HTTP API执行能力。前后端分离架构，后端使用Flask + SQLite，前端使用Vue.js 3 + Element Plus + Monaco Editor。

## 开发环境设置

### 环境初始化
```bash
# 创建虚拟环境
python -m venv .venv

# Windows激活
.venv\Scripts\activate

# Linux激活
source .venv/bin/activate

# 安装核心依赖
pip install flask sqlite-utils
```

### 启动服务
```bash
# 进入服务器目录
cd python_server

# 启动开发服务器
python run_dev.py

# 或使用Flask命令
export FLASK_APP=server.app:app
flask run --host 0.0.0.0 --port 8080
```

### 生产部署
```bash
gunicorn -w 4 -b 0.0.0.0:8080 server.app:app
```

## 项目架构

### 后端核心模块
- `server/app.py`: Flask应用入口，路由配置
- `server/storage.py`: SQLite数据存储层
- `server/routes.py`: 动态路由管理器
- `server/script_engine.py`: 脚本执行引擎
- `server/utils.py`: 工具函数和配置

### 前端结构
- `templates/app_vue.html`: Vue SPA主页面
- `static/vendor/`: 第三方库(Vue, Element Plus, Monaco Editor)
- `static/styles.css`: 自定义样式

### 数据存储
- `scripts/`: Python脚本文件目录
- `data.db`: SQLite数据库(脚本和路由元数据)
- `config.yaml`: 配置文件

## 常用开发命令

### 代码检查
```bash
# 编译检查语法错误
python -m compileall server

# 运行测试
python _smoke_test.py
python _test_*.py
```

### 调试和日志
- 开发模式启用debug: `config.yaml`中设置`debug: true`
- 结构化JSON日志输出到控制台和文件
- 请求追踪使用`request_id`

## API接口规范

### 脚本管理
- `GET /api/scripts`: 获取脚本列表(支持`?q=`搜索)
- `POST /api/scripts`: 创建新脚本
- `GET /api/scripts/{name}`: 获取脚本详情
- `PUT /api/scripts/{name}`: 更新脚本
- `DELETE /api/scripts/{name}`: 删除脚本
- `POST /api/scripts/{name}:test`: 测试脚本执行

### 路由管理
- `GET /api/routes`: 获取路由列表
- `POST /api/routes`: 创建新路由
- `PUT /api/routes/{id}`: 更新路由
- `DELETE /api/routes/{id}`: 删除路由
- `POST /api/routes/{id}:toggle`: 启用/禁用路由

### 脚本执行
- `POST /api/invoke`: 通用脚本执行
- 动态路由: `POST /custom/path` (通过路由映射执行)

## 配置说明

### config.yaml配置项
```yaml
port: 8080              # 服务端口
host: "0.0.0.0"         # 监听地址
cors:                   # 跨域配置
  allow_origin: "*"
  allow_headers: ["Content-Type", "X-API-Key"]
api_key: ""             # API密钥(可选)
db_path: "data.db"      # 数据库路径
debug: true             # 调试模式
allowed_modules: []     # 允许导入的模块白名单
unsafe_allow_all_imports: true  # 允许所有模块(开发环境)
```

## 安全注意事项

### 脚本执行安全
- 生产环境限制`allowed_modules`白名单
- 禁止危险模块如`os.system`
- 考虑使用子进程沙箱执行
- 设置执行超时和内存限制

### API安全
- 可选API Key认证(请求头`X-API-Key`)
- CORS配置限制跨域访问
- 结构化日志记录所有操作

## 开发规范

### Python代码风格
- 遵循PEP 8，4空格缩进
- 函数名使用蛇形命名`save_script`
- 添加类型注解
- 关键逻辑添加中文注释

### 前端代码风格
- Vue 3组合式API
- 组件名使用帕斯卡命名`ScriptEditView`
- 统一UTF-8编码
- 完全中文化界面

### 提交规范
- 使用Conventional Commits格式: `feat(scope): 摘要`
- 中文摘要，控制在50字以内
- 提交前运行代码检查和测试

## 测试策略

### 轻量测试
- `_smoke_test.py`: 基础功能冒烟测试
- `_test_*.py`: 各功能模块测试
- 测试函数命名: `test_功能名`

### 测试重点
- API接口正确性
- 脚本执行安全性
- 数据库操作完整性
- 前端交互功能

## 故障排查

### 常见问题
1. 端口占用: 检查`config.yaml`端口配置
2. 模块导入失败: 检查`allowed_modules`配置
3. 数据库错误: 确认`db_path`权限
4. 前端资源加载失败: 检查静态文件路径

### 日志查看
- 开发环境: 控制台输出
- 生产环境: 结构化JSON日志文件
- 使用`request_id`追踪请求链路