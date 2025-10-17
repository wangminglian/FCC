# Repository Guidelines

## 项目结构与模块组织
- `python_server/server` 持有 Flask 应用，`app.py` 暴露 API，`templates/app_vue.html` 内嵌 Vue + Element Plus 前端，静态资源集中在 `static/`。
- `python_server/scripts` 用于存放业务脚本文件，数据库及运行数据位于 `python_server/data.db`。
- `doc/` 记录需求、线框等文档；`tools/` 存放一次性脚本与自动化辅助文件。

## 构建、测试与本地运行命令
- `python -m venv .venv`；`.venv\Scripts\activate`：创建并激活本地虚拟环境。
- `pip install flask sqlite-utils`：安装运行后台所需的核心依赖（Element Plus/Vue 已内置于静态目录）。
- `python run_dev.py`（于 `python_server/` 执行）：启动开发服务器，默认读取 `config.yaml` 中的 host、port、debug。
- `python -m compileall server`：编译核心服务模块，快速发现语法错误。

## 编码风格与命名约定
- Python 代码遵循 PEP 8，使用 4 空格缩进，首选类型注解与显式返回值；函数命名采用蛇形，如 `save_script`。
- 前端保持现有 Vue 组合式写法，组件名使用帕斯卡命名，如 `ScriptEditView`；文案统一使用 UTF-8。
- 新脚本文件命名必须以 `.py` 结尾，建议使用全小写与下划线。

## 测试规范
- 现有轻量测试集中在 `python_server/_smoke_test.py` 与 `_test_*.py`，调用方式如 `python _smoke_test.py`。
- 新增脚本建议提供 `test_功能名` 的函数或独立 `_test_*.py` 文件；需要与主逻辑分离，方便快速执行。
- 在提交前至少运行 `python -m compileall server` 以及相关 `_test_` 脚本，确保核心 API 与脚本运行正常。

## 提交与 Pull Request 指南
- Git 历史使用 `type(scope): 摘要` 格式，如 `docs(server): 新增需求文档`；摘要保持祈使语气、控制在 50 字以内。
- PR 需包含：变更概述、影响范围、测试命令与结果（必要时附运行日志）、若涉及前端交互请补充截图或动图。
- 关联事项请在描述中引用需求编号或 Issue 链接，便于追踪与归档。

## 配置与安全提示
- `config.yaml` 管理服务端口、调试开关及 API Key；提交前确认未泄露真实密钥。
- 若新增外部依赖，请同步更新指南中的安装命令，并在 `allowed_modules` 白名单中登记，确保脚本引擎可用。
