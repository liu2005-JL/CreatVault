# CreatVault 创意资源库

团队创意资源协作平台：集中存储、预览、搜索和分享图片 / 视频 / 音频 / PDF 等媒体资源。

## ✨ 功能特性

- **资源管理**：上传（单文件 / 批量）、预览、下载、软删除（回收站）、彻底删除
- **媒体预览**：图片 / 视频 / 音频 / PDF 浏览器内联预览与流式播放（支持 Range 拖动进度条）
- **高级搜索**：关键词（含 MIME 类型，如 `png` / `mp4`）+ 类型筛选（图片 / 视频 / 音频 / PDF / 压缩包）+ 标签 + 分类组合过滤
- **团队共享**：成员之间可互相查看、下载、分享资源；仅上传者或管理员可修改 / 删除
- **分享链接**：一键生成带有效期的分享链接
- **分类 & 标签**：多级分类树、标签管理
- **评论**：资源评论区
- **权限体系**：admin / member / viewer 三种角色（RBAC）
- **数据看板**（管理员）：上传趋势、资源热度榜、用户活跃度、存储分布
- **系统设置**（管理员）：存储配额、注册开关（持久化）
- **安全**：JWT 双令牌（access + refresh）与黑名单吊销、登录失败限流、MIME 白名单校验、上传大小限制、操作日志（含 IP）

## 🧱 技术栈

| 层 | 技术 |
|---|---|
| 后端 | Python 3.12 · FastAPI · SQLAlchemy 2 (async) · Pydantic v2 |
| 数据库 | PostgreSQL 15 · Redis 7 |
| 异步任务 | Celery（缩略图生成、报表、回收站清理） |
| 前端 | React 18 · TypeScript · Vite · TailwindCSS · Recharts |
| 部署 | Docker Compose（app / worker / frontend / postgres / redis） |

## 🚀 快速开始（Docker）

```bash
# 1. 复制环境变量并修改
cp .env.example .env   # 不存在则按需创建

# 2. 构建镜像并启动全部服务
docker compose up -d --build
```

启动后：

| 服务 | 地址 |
|---|---|
| 前端 | http://localhost:5173 |
| 后端 API | http://localhost:8000 |
| API 文档 (Swagger) | http://localhost:8000/docs |
| 健康检查 | http://localhost:8000/health |

首次启动时应用会自动建表并初始化 `admin` / `member` / `viewer` 三个角色，无需手动迁移。

### 创建管理员账号

```bash
docker compose exec \
  -e ADMIN_USERNAME=admin \
  -e ADMIN_EMAIL=admin@creatvault.local \
  -e ADMIN_PASSWORD='你的密码(至少8位)' \
  app python -m app.create_admin
```

> ⚠️ 删除容器卷（`docker compose down -v`）会清空数据库，需重新创建管理员。

## 🧪 本地开发 & 测试

### 后端

```bash
# 依赖（虚拟环境）
pip install -r requirements.txt

# 依赖服务（PostgreSQL / Redis 可用 docker compose 启动）
docker compose up -d postgres redis

# 运行测试（使用真实 PostgreSQL + Redis）
python -m pytest tests
```

### 前端

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
npm run build      # 类型检查 + 生产构建
```

## 📁 项目结构

```
├── app/                    # 后端
│   ├── api/v1/             # 路由：auth/users/resources/search/categories/tags/analytics/admin
│   ├── core/               # 配置、数据库、安全、请求上下文
│   ├── models/             # SQLAlchemy 模型
│   ├── schemas/            # Pydantic 校验模型
│   ├── services/           # 业务逻辑（上传/搜索/认证/分析/设置…）
│   ├── tasks/              # Celery 任务
│   ├── middleware/         # 日志中间件
│   └── create_admin.py     # 管理员创建脚本
├── frontend/               # React + Vite 前端
│   └── src/
│       ├── api/client.ts   # axios 封装（token 自动刷新）
│       ├── context/        # 认证上下文
│       ├── components/     # 布局与通用组件
│       └── pages/          # 页面
├── migrations/             # Alembic 骨架（当前由应用启动自动建表）
├── tests/                  # pytest 测试
├── docker-compose.yml
└── Dockerfile
```

## 🔌 主要 API 概览（前缀 `/api/v1`）

| 模块 | 端点 |
|---|---|
| 认证 | `POST /auth/register` `POST /auth/login` `POST /auth/refresh` `POST /auth/logout` |
| 用户 | `GET/PUT /users/me` `GET /users`（管理员）`PUT/DELETE /users/{id}/...`（管理员） |
| 资源 | `POST /resources/upload[/batch]` `GET/PUT/DELETE /resources/{id}` `GET /resources/{id}/download` `GET /resources/download/{token}` `POST /resources/{id}/share` `GET /resources/shared/{token}` |
| 评论 | `POST/GET /resources/{id}/comments` |
| 搜索 | `GET /search?q=&mime_type=&tags=&category_id=&page=` |
| 分类 / 标签 | `CRUD /categories` `CRUD /tags` |
| 分析 | `GET /analytics/*`（管理员） |
| 管理 | `GET /admin/logs` `GET /admin/recycle-bin` `POST/DELETE /admin/recycle-bin/{id}/...` `PUT /admin/settings` |

## 📄 License

[MIT](./LICENSE)
