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
- 请确保宿主机存在 /opt/fcc/config 目录并包含 config.prod.yaml 文件；目录或文件缺失会导致绑定挂载失败。
3. 运行容器前，将配置文件挂载或设置环境变量 `PYSV_CONFIG=/app/python_server/config.prod.yaml`。

## 3. Dockerfile 示例
在项目根目录创建 `Dockerfile`（若已存在可按需调整）。为应对国内网络环境，可通过构建参数切换镜像源，并借助 BuildKit 缓存提速：

```dockerfile
FROM python:3.11-slim

ARG DEBIAN_FRONTEND=noninteractive
ARG DEBIAN_MIRROR=mirrors.aliyun.com
ARG PYPI_MIRROR=https://mirrors.aliyun.com/pypi/simple
ARG PYPI_TRUSTED_HOST=mirrors.aliyun.com

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_INDEX_URL=${PYPI_MIRROR} \
    PIP_TRUSTED_HOST=${PYPI_TRUSTED_HOST}

WORKDIR /app

# 利用 BuildKit 缓存 apt，并在检测到文件时替换默认 Debian 镜像源
RUN --mount=type=cache,target=/var/cache/apt \
    --mount=type=cache,target=/var/lib/apt/lists \
    set -eux; \
    if [ -f /etc/apt/sources.list ]; then \
      sed -i "s@deb.debian.org@${DEBIAN_MIRROR}@g; s@security.debian.org@${DEBIAN_MIRROR}@g" /etc/apt/sources.list; \
    fi; \
    if [ -f /etc/apt/sources.list.d/debian.sources ]; then \
      sed -i "s@deb.debian.org@${DEBIAN_MIRROR}@g" /etc/apt/sources.list.d/debian.sources; \
      sed -i "s@security.debian.org@${DEBIAN_MIRROR}@g" /etc/apt/sources.list.d/debian.sources; \
    fi; \
    apt-get -o Acquire::ForceIPv4=true update && \
    apt-get install -y --no-install-recommends ca-certificates build-essential && \
    rm -rf /var/lib/apt/lists/*

COPY python_server ./python_server

WORKDIR /app/python_server

RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --upgrade pip setuptools wheel && \
    pip install flask sqlite-utils pyyaml && \
    python -m compileall server

# 默认为生产配置，可按需覆盖
ENV PYSV_CONFIG=/app/python_server/config.prod.yaml \
    PYSV_API_KEY=""

EXPOSE 8080

CMD ["python", "run_dev.py"]
```

> 构建时可通过 `--build-arg DEBIAN_MIRROR=https://mirrors.tuna.tsinghua.edu.cn/debian` 或 `--build-arg PYPI_MIRROR=https://pypi.tuna.tsinghua.edu.cn/simple` 指定其他镜像；若使用传统 Docker 引擎，请先设置 `DOCKER_BUILDKIT=1` 以启用缓存挂载。上述条件判断仅在检测到 `/etc/apt/sources.list` 或 `debian.sources` 时执行替换，可避免 Debian Bookworm 之后因文件缺失触发的 `sed` 报错。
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
  -v /opt/fcc/config:/app/python_server/config:ro \
  -e PYSV_CONFIG=/app/python_server/config/config.prod.yaml \
  -e PYSV_API_KEY="" \
  fcc/python-server:latest
```

说明：
- 将 `PYSV_API_KEY` 替换为实际密钥；为空表示不启用认证。
- 请确保宿主机存在 `/opt/fcc/config` 目录并已写入 `config.prod.yaml`，目录或文件缺失会导致绑定挂载失败。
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
      PYSV_CONFIG: /app/python_server/config/config.prod.yaml
      PYSV_API_KEY: "你的访问密钥"
    volumes:
      - /opt/fcc/runtime/scripts:/app/python_server/scripts
      - /opt/fcc/runtime/data:/app/python_server/data
      - /opt/fcc/config:/app/python_server/config:ro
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

