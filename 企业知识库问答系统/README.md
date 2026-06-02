# 企业智能知识库问答系统 — 项目文档

## 概览

基于 RAG（检索增强生成）技术的企业级智能知识库问答系统。
支持多格式文档上传、向量检索、AI智能对话、多用户管理。

### 技术栈

| 层 | 技术 |
|----|------|
| 前端 | Vue3 + TypeScript + Pinia + Element Plus |
| 后端 | Python + FastAPI + LangChain |
| 向量库 | Milvus |
| 缓存 | Redis |
| 数据库 | MySQL 8.0 |
| LLM | OpenAI / DeepSeek / 通义千问 |
| 部署 | Docker Compose |

## 快速开始

### 1. 配置

```bash
# 复制环境变量
cp deploy/.env.example deploy/.env
# 编辑 .env 填入 LLM API Key
vim deploy/.env
```

### 2. 一键部署

```bash
cd enterprise-knowledge-base
bash deploy/deploy.sh
```

### 3. 访问

- **Web**: http://localhost
- **API文档**: http://localhost/docs

## 项目结构

```
enterprise-knowledge-base/
├── backend/              # Python 后端
│   ├── app/
│   │   ├── api/          # FastAPI 路由
│   │   ├── core/         # 核心引擎 (RAG/LLM/Milvus)
│   │   ├── models/       # 数据模型
│   │   ├── services/     # 业务服务
│   │   ├── config.py     # 配置
│   │   └── main.py       # 入口
│   └── Dockerfile
├── frontend/             # Vue3 前端
├── deploy/               # 部署配置
│   ├── docker-compose.yml
│   ├── nginx.conf
│   └── .env
└── docs/                 # 文档
```

## API 文档

启动后访问 http://localhost/docs 查看完整的 OpenAPI 文档。

### 主要接口

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | /api/chat | 发送聊天消息 |
| GET | /api/chat/conversations | 会话列表 |
| GET | /api/chat/conversations/:id/messages | 消息历史 |
| POST | /api/knowledge/bases | 创建知识库 |
| GET | /api/knowledge/bases | 知识库列表 |
| POST | /api/knowledge/bases/:id/documents/upload | 上传文档 |
| DELETE | /api/knowledge/bases/:id/documents/:doc_id | 删除文档 |
| GET | /health | 健康检查 |

## 核心流程

```
用户提问 → 问题重写 → Milvus 向量检索 → 重排序
    → 上下文组装 → LLM 生成回答 → 返回 (含来源引用)
```
