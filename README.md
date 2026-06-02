<p align="center">
  <h1 align="center">🏆 Excellent Work</h1>
  <p align="center">个人优秀 AI 项目合集</p>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-blue?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Vue-3.x-4FC08D?logo=vue.js&logoColor=white" alt="Vue">
  <img src="https://img.shields.io/badge/LangChain-latest-1C3C3C?logo=langchain&logoColor=white" alt="LangChain">
  <img src="https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/license-MIT-green" alt="License">
</p>

---

## 📂 项目列表

| 序号 | 项目 | 简介 | 核心技术 |
|:---:|------|------|----------|
| 1 | [**企业知识库问答系统**](企业知识库问答系统/) | 企业级 RAG 知识库问答平台，支持多格式文档、智能检索与 LLM 生成 | LangChain · Milvus · Redis · MySQL/SQLite |
| 2 | [**智能客服系统**](智能客服系统/) | 基于 RAG 的智能客服，支持流式输出、多轮对话、语音输入 | LangChain · ChromaDB · ONNX · SSE |

---

## 🧠 项目一：企业知识库问答系统

> 独立完成的全栈 RAG 项目，从架构设计到代码实现

**完整实现 RAG 管道：** 问题重写 → 向量检索 → 重排序 → LLM 流式生成

### 核心亮点

- 🚀 **自研降级组件**：`MemoryVectorStore` / `MemoryCache`，无 Milvus/Redis 也可运行
- 🗄️ **数据库双模式**：自定义 SQLAlchemy 类型，一套代码兼容 MySQL / SQLite
- 🐳 **Docker Compose 编排**：7 个服务一键部署（API、Nginx、MySQL、Redis、Milvus、etcd、MinIO）
- 📄 **五格式文档解析**：PDF / DOCX / HTML / Markdown / TXT
- 🎯 **Cross-Encoder 重排序**：提升检索精准度，回答附带来源引用

### 架构

```
用户(Vue3) → Nginx → FastAPI → LangChain RAG 引擎
                                    ├── Milvus (向量检索)
                                    ├── Redis (会话缓存)
                                    └── MySQL/SQLite (元数据)
```

[📖 详细文档 →](企业知识库问答系统/)

---

## 💬 项目二：智能客服系统

> 轻量级 RAG 智能客服，纯本地向量化 + 云端 LLM

### 核心亮点

- 🔌 **纯本地向量化**：ChromaDB + ONNX MiniLM，无需外部 Embedding API
- ⚡ **SSE 流式输出**：逐 token 实时渲染，打字机效果
- 🎤 **语音输入**：Web Speech API，支持语音转文字提问
- 📝 **灵活知识注入**：文件上传 / 文本粘贴 / URL 导入三种方式
- 📊 **日志追踪**：内置日志查询 API，支持按级别过滤

### 架构

```
用户(HTML5) → FastAPI → LangChain RAG
              ├── ChromaDB (本地向量库)
              ├── ONNX MiniLM (本地 Embedding)
              └── DeepSeek Chat (云端 LLM)
```

[📖 详细文档 →](智能客服系统/)

---

## 🛠️ 技术栈对比

| 维度 | 企业知识库问答系统 | 智能客服系统 |
|------|:--:|:--:|
| 后端框架 | FastAPI | FastAPI |
| AI 框架 | LangChain | LangChain |
| 向量数据库 | Milvus（含自研降级） | ChromaDB（本地） |
| Embedding | OpenAI / 本地模型 | ONNX MiniLM（纯本地） |
| 关系数据库 | MySQL / SQLite 双模式 | 无（内存管理） |
| 缓存 | Redis（含自研降级） | 内存字典 |
| 前端 | Vue 3 + Element Plus | 原生 HTML/CSS/JS |
| LLM | OpenAI / DeepSeek / 通义千问 | DeepSeek Chat |
| 部署 | Docker Compose (7 服务) | Docker Compose (2 服务) |
| 适用场景 | 企业级知识管理 | 轻量客服/FAQ |

---

## 🚀 快速开始

```bash
# 克隆仓库
git clone git@github.com:Ytq0809/Excellent-work.git
cd Excellent-work

# 企业知识库问答系统
cd 企业知识库问答系统
cp deploy/.env.example deploy/.env   # 编辑填入 API Key
bash deploy/deploy.sh                 # 一键部署

# 智能客服系统
cd 智能客服系统
cp .env.example .env                  # 编辑填入 API Key
pip install -r requirements.txt
python run.py                         # 启动！
```

---

## 📄 License

MIT License © 2025 [Ytq0809](https://github.com/Ytq0809)

---

🤖 *维护者 [@Ytq0809](https://github.com/Ytq0809)*
