<p align="center">
  <h1 align="center">💬 智能客服系统</h1>
  <p align="center">基于 RAG 的智能客服问答系统</p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/LangChain-latest-1C3C3C?logo=langchain&logoColor=white" alt="LangChain">
  <img src="https://img.shields.io/badge/ChromaDB-向量库-4A90D9" alt="ChromaDB">
  <img src="https://img.shields.io/badge/ONNX-Embedding-063B6D?logo=onnx&logoColor=white" alt="ONNX">
  <img src="https://img.shields.io/badge/SSE-流式输出-orange" alt="SSE">
  <img src="https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License">
</p>

---

## 📖 项目概述

轻量级 RAG 智能客服系统，采用**纯本地向量化 + 云端 LLM** 的混合架构。ChromaDB + ONNX MiniLM 实现离线 Embedding（无需外部 API），DeepSeek Chat 提供强大的语言生成能力。

### RAG 流程

```
用户提问 → ChromaDB 向量检索 → 上下文组装 → DeepSeek LLM 生成 → SSE 流式输出
```

---

## ✨ 功能特性

| 特性 | 说明 |
|------|------|
| 🔍 **RAG 检索** | ChromaDB + ONNX MiniLM（纯本地离线）+ DeepSeek Chat |
| ⚡ **SSE 流式输出** | Server-Sent Events 逐 token 实时渲染，打字机效果 |
| 💬 **多轮对话** | 内存会话管理器，支持上下文记忆，可清除历史 |
| 📝 **灵活知识注入** | 文件上传 / 文本粘贴 / URL 导入三种方式 |
| 📄 **多格式支持** | TXT / Markdown / PDF / DOCX |
| 🎤 **语音输入** | Web Speech API，支持语音转文字提问 |
| 📊 **日志追踪** | 内置日志查询 API，支持按级别（INFO/WARNING/ERROR）过滤 |
| 🐳 **Docker 部署** | Docker Compose 一键启动，含 Nginx 反向代理 |
| 🛡️ **异常处理** | 全局统一 JSON 错误响应 |

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────┐
│        前端 (原生 HTML/CSS/JS)        │
│  ┌────────────┐  ┌────────────────┐  │
│  │ 完整版 5页  │  │ 简化聊天版     │  │
│  └─────┬──────┘  └───────┬────────┘  │
└────────┼─────────────────┼───────────┘
         │                 │
┌────────┴─────────────────┴───────────┐
│            API 层 (FastAPI)           │
│  ┌────────┐ ┌────────┐ ┌────────┐   │
│  │  Chat  │ │Knowledge│ │  Logs  │   │
│  └───┬────┘ └───┬─────┘ └───┬────┘   │
└──────┼──────────┼───────────┼────────┘
       │          │           │
┌──────┴──────────┴───────────┴────────┐
│             RAG 引擎 (LangChain)       │
│  ┌──────────┐  ┌──────────────────┐  │
│  │ChromaDB  │  │ ONNX MiniLM-L6-V2│  │
│  │(向量存储) │  │  (本地 Embedding) │  │
│  └──────────┘  └──────────────────┘  │
└──────────────────────────────────────┘
       │
┌──────┴───────────────────────────────┐
│         DeepSeek Chat (云端 LLM)       │
└──────────────────────────────────────┘
```

---

## 🚀 快速开始

### 前置要求
- Python 3.12+
- DeepSeek API Key（或其他兼容 OpenAI 接口的 API）

### 本地启动

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 配置 API Key
cp .env.example .env
# 编辑 .env，填入 OPENAI_API_KEY

# 3. 启动后端
python run.py
# → API:      http://localhost:8000
# → Docs:     http://localhost:8000/docs

# 4. 启动前端（新终端）
python3 -m http.server 8080 --directory frontend
# → 前端:     http://localhost:8080/
```

### Docker 部署

```bash
docker compose up -d
# → API:      http://localhost:8000
# → 前端:     http://localhost:8080
```

---

## 📡 API 端点

### 对话

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/chat` | 发送消息（非流式 JSON） |
| POST | `/api/chat/stream` | 发送消息（SSE 流式） |
| GET | `/api/chat/history` | 获取会话历史 |
| GET | `/api/chat/sessions` | 活跃会话列表 |
| DELETE | `/api/chat/{session_id}` | 清除指定会话 |

### 知识库

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/knowledge/upload` | 上传文件 |
| POST | `/api/knowledge/upload-text` | 粘贴文本 |
| POST | `/api/knowledge/upload-url` | 从 URL 导入 |
| GET | `/api/knowledge/documents` | 文档列表 |
| GET | `/api/knowledge/sources` | 按来源聚合 |
| GET | `/api/knowledge/stats` | 统计信息 |
| DELETE | `/api/knowledge/{doc_id}` | 删除指定文档 |
| DELETE | `/api/knowledge/source/{name}` | 按来源批量删除 |
| DELETE | `/api/knowledge/all/clear` | 清空全部知识库 |

### 系统

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查 |
| GET | `/ping` | Ping |
| GET | `/rag-status` | RAG 引擎状态 |
| GET | `/logs` | 查询日志 |
| GET | `/logs/levels` | 日志级别分布 |

启动后访问 `http://localhost:8000/docs` 查看完整的 OpenAPI Swagger 交互式文档。

---

## 📁 项目结构

```
智能客服系统/
├── app/
│   ├── api/                    # API 路由
│   │   ├── chat.py             #   对话（流式 SSE + 非流式）
│   │   ├── knowledge.py        #   知识库 CRUD
│   │   ├── health.py           #   健康检查 + 异常处理
│   │   └── logs.py             #   日志查询 API
│   ├── core/
│   │   └── rag.py              #   RAG 引擎核心（检索 + 生成）
│   ├── models/
│   │   └── schemas.py          #   Pydantic 数据模型
│   ├── services/
│   │   └── document_parser.py  #   多格式文档解析器
│   ├── utils/
│   │   └── logger.py           #   日志工具
│   └── main.py                 #   应用入口
├── frontend/
│   ├── index.html              #   完整前端（5 个功能页面）
│   ├── chat_simple.html        #   简化聊天版
│   └── config.js               #   API 地址配置
├── data/
│   ├── knowledge/              #   示例知识库文档
│   └── chroma_db/              #   ChromaDB 向量数据
├── deploy/                     #   部署配置
│   ├── nginx.conf              #   Nginx 配置
│   └── deploy.sh               #   部署脚本
├── run.py                      #   启动入口
├── test_rag.py                 #   RAG 测试脚本
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example                #   环境变量模板
```

---

## 🎯 技术选型理由

| 组件 | 选型 | 理由 |
|------|------|------|
| 向量库 | ChromaDB | 轻量、内嵌式，无需独立部署 |
| Embedding | ONNX MiniLM-L6-V2 | 纯本地运行，无 API 费用，384 维轻量 |
| LLM | DeepSeek Chat | 高性价比，兼容 OpenAI SDK |
| 前端 | 原生 HTML/CSS/JS | 零构建步骤，打开即用 |
| 流式输出 | SSE | 比 WebSocket 更简单，HTTP 原生支持 |

---

## 📄 License

MIT License © 2025 [Ytq0809](https://github.com/Ytq0809)
