<p align="center">
  <h1 align="center">🏢 企业智能知识库问答系统</h1>
  <p align="center">基于 RAG 的企业级知识库问答平台</p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Vue-3.x-4FC08D?logo=vue.js&logoColor=white" alt="Vue">
  <img src="https://img.shields.io/badge/LangChain-latest-1C3C3C?logo=langchain&logoColor=white" alt="LangChain">
  <img src="https://img.shields.io/badge/Milvus-向量库-00A1EA?logo=milvus&logoColor=white" alt="Milvus">
  <img src="https://img.shields.io/badge/MySQL-8.0-4479A1?logo=mysql&logoColor=white" alt="MySQL">
  <img src="https://img.shields.io/badge/Redis-缓存-DC382D?logo=redis&logoColor=white" alt="Redis">
  <img src="https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License">
</p>

---

## 📖 项目概述

支持 PDF / DOCX / HTML / Markdown / TXT 多格式文档上传、智能分块与向量化存储，完整实现 RAG 管道：

```
用户提问 → 上下文感知问题重写 → Milvus 语义检索
    → Cross-Encoder 重排序 → LLM 流式生成回答（含来源引用）
```

**自研降级方案**：在无 Milvus/Redis 的生产环境中，自动切换为内存向量存储和内存缓存，降低中小企业部署门槛。

---

## ✨ 核心功能

### 1. 知识库管理
- 创建 / 编辑 / 删除知识库，自定义分块策略（`chunk_size` / `chunk_overlap`）
- 支持 PDF、DOCX、TXT、Markdown、HTML 五种格式文档上传
- 文档自动解析 → 智能分块 → 向量化 → 存入向量数据库，全流程异步处理

### 2. RAG 智能问答
- **问题重写**（上下文感知）→ **向量检索**（Top-K）→ **Cross-Encoder 重排序** → **上下文组装** → **LLM 流式生成**
- 回答附带来源引用（文档编号 + 相关度评分），答案可追溯
- 多轮对话支持，自动感知对话背景

### 3. 服务降级与容错
- 🔄 **MemoryVectorStore**：Milvus 不可用时自动切换为内存向量存储，核心检索功能不中断
- 🔄 **MemoryCache**：Redis 不可用时自动切换为内存缓存，支持 TTL 过期和模式匹配删除
- 🔄 **数据库双模式**：开发环境 SQLite（零依赖），生产环境 MySQL，通过自定义 `CompatJSON` 类型无缝兼容

### 4. 工程化设计
- FastAPI 生命周期管理，优雅启停各服务连接
- 滑动窗口 API 速率限制
- Docker Compose 编排 7 个服务，一键部署
- OpenAPI 自动文档生成

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                    用户层 (Vue 3)                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ 管理后台 │  │ 问答界面 │  │ 知识库   │              │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘              │
└───────┼──────────────┼──────────────┼──────────────────┘
        │              │              │
┌───────┴──────────────┴──────────────┴──────────────────┐
│                  网关层 (Nginx)                          │
└───────┬───────────────────────────────────────────────┘
        │
┌───────┴───────────────────────────────────────────────┐
│                 API 层 (FastAPI)                        │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ Chat API │  │ 知识库API│  │ 管理API  │              │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘              │
└───────┼──────────────┼──────────────┼──────────────────┘
        │              │              │
┌───────┴──────────────┴──────────────┴──────────────────┐
│                 业务服务层 (LangChain)                    │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ QA Chain │  │ RAG Chain│  │ 文档处理 │              │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘              │
└───────┼──────────────┼──────────────┼──────────────────┘
        │              │              │
┌───────┴──────────────┴──────────────┴──────────────────┐
│                   数据层                                  │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │  Milvus  │  │  Redis   │  │MySQL/SQLite│            │
│  │ (向量)   │  │ (缓存)   │  │ (结构化)  │              │
│  └──────────┘  └──────────┘  └──────────┘              │
└─────────────────────────────────────────────────────────┘
```

---

## 🗄️ 数据库设计

### Milvus Collection

| 字段 | 类型 | 说明 |
|------|------|------|
| `id` | INT64 | 主键 |
| `vector` | FLOAT_VECTOR(1536) | OpenAI Embedding |
| `chunk_text` | VARCHAR(65535) | 文本块 |
| `document_id` | INT64 | 文档 ID |
| `knowledge_base_id` | INT64 | 知识库 ID |
| `chunk_index` | INT32 | 块序号 |

索引类型：`IVF_FLAT`, `nlist=1024`, `metric_type=IP`

### Redis 缓存策略

| Key Pattern | 用途 | TTL |
|------------|------|-----|
| `session:{id}` | 会话上下文 | 1h |
| `doc:{id}:chunks` | 文档分块缓存 | 30min |
| `rate_limit:{ip}` | API 限流 | 1s~1min |
| `llm:cache:{hash}` | LLM 结果缓存 | 1h |

---

## 🚀 快速开始

### 前置要求
- Docker & Docker Compose
- OpenAI / DeepSeek / 通义千问 API Key

### 一键部署

```bash
# 1. 配置环境变量
cp deploy/.env.example deploy/.env
vim deploy/.env   # 填入你的 LLM API Key

# 2. 启动全部服务（7 个容器）
bash deploy/deploy.sh

# 3. 访问
# Web 界面:  http://localhost
# API 文档:  http://localhost/docs (OpenAPI Swagger)
# 健康检查:  http://localhost/health
```

### 本地开发

```bash
# 后端
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# 前端
cd frontend
npm install
npm run dev
```

---

## 📡 API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat` | 发送聊天消息（流式） |
| GET | `/api/chat/conversations` | 会话列表 |
| GET | `/api/chat/conversations/{id}/messages` | 消息历史 |
| POST | `/api/knowledge/bases` | 创建知识库 |
| GET | `/api/knowledge/bases` | 知识库列表 |
| POST | `/api/knowledge/bases/{id}/documents/upload` | 上传文档 |
| DELETE | `/api/knowledge/bases/{id}/documents/{doc_id}` | 删除文档 |
| GET | `/health` | 健康检查 |

启动后访问 `http://localhost/docs` 查看完整的 OpenAPI 交互式文档。

---

## 📁 项目结构

```
企业知识库问答系统/
├── backend/                    # Python 后端
│   ├── app/
│   │   ├── api/                # FastAPI 路由
│   │   │   ├── chat.py         #   对话接口（流式 SSE）
│   │   │   ├── knowledge.py    #   知识库 CRUD
│   │   │   └── health.py       #   健康检查
│   │   ├── core/               # 核心引擎
│   │   │   ├── rag.py          #   RAG 检索增强生成
│   │   │   ├── llm.py          #   LLM 多供应商适配
│   │   │   ├── milvus.py       #   Milvus + 内存降级
│   │   │   ├── cache.py        #   Redis + 内存降级
│   │   │   └── database.py     #   MySQL/SQLite 双模式
│   │   ├── models/             # 数据模型 (Pydantic + SQLAlchemy)
│   │   ├── services/           # 业务服务
│   │   │   ├── document_parser.py  # 多格式文档解析
│   │   │   └── reranker.py         # Cross-Encoder 重排序
│   │   ├── config.py           # 配置管理
│   │   └── main.py             # 应用入口
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/                   # Vue 3 前端
│   ├── src/
│   │   ├── views/              # 页面组件
│   │   │   ├── ChatView.vue        # 问答界面
│   │   │   ├── KnowledgeView.vue   # 知识库管理
│   │   │   └── KnowledgeDetail.vue # 文档管理
│   │   ├── api/                # API 封装
│   │   ├── stores/             # Pinia 状态管理
│   │   └── router/             # 路由配置
│   └── vite.config.ts
├── deploy/                     # 部署配置
│   ├── docker-compose.yml      # 7 服务编排
│   ├── nginx.conf              # Nginx 反向代理
│   ├── deploy.sh               # 一键部署脚本
│   └── .env.example            # 环境变量模板
├── docs/                       # 文档
│   ├── ARCHITECTURE.md         # 架构设计文档
│   └── 简历项目描述.md          # 项目描述
└── .env.example                # 环境变量模板
```

---

## 🎯 项目亮点

| 亮点 | 说明 |
|------|------|
| 🔧 自研降级组件 | Milvus/Redis 不可用时自动切换内存方案，零基础设施也能跑 |
| 🔗 完整 RAG 链路 | 从文档解析到 LLM 生成，覆盖检索增强生成每个环节 |
| 🗄️ 数据库双模式 | 自定义 SQLAlchemy 类型装饰器，一套代码兼容 MySQL + SQLite |
| ⚡ 全链路异步 | FastAPI + asyncio + aiomysql，文档处理异步化不阻塞 API |
| 🐳 容器化部署 | 7 个服务 Docker Compose 编排，一键启动 |
| 📄 多格式文档 | 支持 PDF/DOCX/HTML/MD/TXT 五种格式解析 |

---

## 📄 License

MIT License © 2025 [Ytq0809](https://github.com/Ytq0809)
