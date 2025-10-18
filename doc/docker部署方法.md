# Docker 部署方法

## 1. 环境与前置准备
- 一台 64 位 Linux 服务器（建议 Ubuntu 20.04+/CentOS 8+），已安装 Docker 23+ 与 docker compose v2。
- 具备拉取源码的权限，将项目同步至服务器目录，例如 `/opt/fcc`。
- 若需要持久化脚本或数据库文件，请预先规划宿主机目录，例如：
  - `/opt/fcc/runtime/scripts` 用于保存业务脚本。
  - `/opt/fcc/runtime/data` 用于保存 `data.db`。

> 建议在部署前执行 `python -m compileall server`（本地或 CI 中）以提前发现语法问题。

## 2. 配置文件准备
1. 复制 `python_server/config.yaml` 为生产配置，如 `python_server/config.prod.yaml`。
2. 关键字段建议调整：
   - `port`: 容器内监听端口，默认 `8080`。
   - `host`: 保持 `0.0.0.0` 以允许容器对外暴露。
   - `db_path`: 修改为容器内绝对路径，例如 `/app/python_server/data/data.db`。
   - `scripts_dir`: 如需覆盖，设置 `/app/python_server/scripts`。
   - `debug`: 生产环境设置为 `false`。
   - `api_key`: 视需求设置访问密钥，可通过环境变量 `PYSV_API_KEY` 覆盖。
3. 运行容器前，将配置文件挂载或设置环境变量 `PYSV_CONFIG=/app/python_server/config.prod.yaml`。

## 3. Dockerfile 示例
在项目根目录创建 `Dockerfile`（若已存在可按需调整）：

```dockerfile
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY python_server ./python_server

WORKDIR /app/python_server

RUN pip install --no-cache-dir flask sqlite-utils pyyaml \
    && python -m compileall server

# 默认为生产配置，可按需覆盖
ENV PYSV_CONFIG=/app/python_server/config.prod.yaml \
    PYSV_API_KEY=""

EXPOSE 8080

CMD ["python", "run_dev.py"]
```

> 如需使用多阶段构建，可在基础镜像中预先安装依赖，再将 `python_server` 拷贝到运行镜像，减小最终镜像体积。

## 4. 构建镜像
在项目根目录执行：

```bash
docker build -t fcc/python-server:latest .
```

若需要区分环境，可使用 `-t fcc/python-server:prod-20241018` 等命名。

## 5. 运行容器
推荐将配置与数据目录挂载到宿主机：

```bash
docker run -d \
  --name fcc-python-server \
  -p 8080:8080 \
  -v /opt/fcc/runtime/scripts:/app/python_server/scripts \
  -v /opt/fcc/runtime/data:/app/python_server/data \
  -v /opt/fcc/config/config.prod.yaml:/app/python_server/config.prod.yaml:ro \
  -e PYSV_CONFIG=/app/python_server/config.prod.yaml \
  -e PYSV_API_KEY=你的访问密钥 \
  fcc/python-server:latest
```

说明：
- 将 `PYSV_API_KEY` 替换为实际密钥；为空表示不启用认证。
- 若需要自定义端口，可调整 `-p 外部端口:8080`。
- 数据库目录挂载到 `/app/python_server/data`，运行时会在该目录下生成 `data.db`。

## 6. docker compose 示例（可选）
创建 `docker-compose.yml`：

```yaml
services:
  script-server:
    image: fcc/python-server:latest
    container_name: fcc-python-server
    ports:
      - "8080:8080"
    environment:
      PYSV_CONFIG: /app/python_server/config.prod.yaml
      PYSV_API_KEY: "你的访问密钥"
    volumes:
      - /opt/fcc/runtime/scripts:/app/python_server/scripts
      - /opt/fcc/runtime/data:/app/python_server/data
      - /opt/fcc/config/config.prod.yaml:/app/python_server/config.prod.yaml:ro
    restart: unless-stopped
```

启动：

```bash
docker compose up -d
```

## 7. 验证部署
1. 查看容器日志确认启动成功：
   ```bash
   docker logs -f fcc-python-server
   ```
2. 在宿主机访问健康检查接口：
   ```bash
   curl http://127.0.0.1:8080/healthz
   ```
   响应应包含 `{"status":"ok"}`。
3. 登录 `http://服务器IP:8080/ui/scripts` 确认前端可访问。

## 8. 日常维护
- **脚本更新**：直接编辑挂载目录 `/opt/fcc/runtime/scripts`，或通过 Web 界面创建新脚本。
- **数据库备份**：周期性复制 `/opt/fcc/runtime/data/data.db`。
- **镜像更新**：重新执行构建命令并替换运行中的容器，确保挂载数据不丢失。
- **安全强化**：根据需要限制防火墙端口，并设置强壮的 `PYSV_API_KEY`。

## 9. 常见问题
- **启动后访问失败**：确认 `config.prod.yaml` 中 `host` 为 `0.0.0.0`，且 Docker 端口映射正确。
- **数据库路径错误**：确保 `db_path` 指向容器内真实存在的文件路径，例如 `/app/python_server/data/data.db`。
- **权限问题**：宿主机挂载目录需要 Docker 用户可写，可通过 `chown -R 1000:1000 /opt/fcc/runtime` 赋权（依据容器内 UID 调整）。

至此，即可在 Linux 环境下通过 Docker 完成项目部署。  
若后续增加外部依赖，请同步更新镜像构建步骤与配置说明。

