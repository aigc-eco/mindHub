# Dev Incremental Builds

避免每次改代码都全量重走 Dockerfile.app / frontend/Dockerfile。

## 一次性准备

```bash
# ===== 后端 =====
# 保存 builder 阶段（Go + 打进镜像层的 module + Rust）。旧 base 若只有 ~165MB、
# 没有 gin，说明依赖只在 BuildKit cache 里，每次 Dockerfile.dev 都会重新 download。
docker build --target builder -t mindhub-dev-base:latest -f docker/Dockerfile.app .
# 验证：docker run --rm mindhub-dev-base:latest du -sh /go/pkg/mod   # 应有数 GB

# ===== 前端 =====
# 保存 npm ci 后的 node_modules 层
docker build -f frontend/Dockerfile.dev-base -t mindhub-ui-dev-base:latest frontend/
```


## 每次改代码后

```bash
# ===== 后端改 Go 代码 =====
docker build -f docker/Dockerfile.dev -t hehe/mindhub-app:dev .
docker compose stop app
# 修改 docker-compose.yml 中 app.image 为 hehe/mindhub-app:dev，或
docker compose up -d app

# ===== 前端改 Vue/TS 代码 =====
docker build -f frontend/Dockerfile.dev -t hehe/mindhub-ui:dev frontend/
docker compose stop frontend
docker compose up -d frontend
```

## 文件说明

| 文件 | 用途 |
|------|------|
| `docker/Dockerfile.dev` | 后端增量构建：`FROM mindhub-dev-base` → COPY → `make build-prod` → 叠到运行时镜像 |
| `docker/Dockerfile.app` | 原版完整构建（不动它） |
| `frontend/Dockerfile.dev-base` | 一次性：`npm ci` 层保存为 `mindhub-ui-dev-base` |
| `frontend/Dockerfile.dev` | 前端增量构建：`FROM mindhub-ui-dev-base` → COPY → `npm run build` → 叠到 nginx 镜像 |
| `frontend/Dockerfile` | 原版完整构建（不动它） |