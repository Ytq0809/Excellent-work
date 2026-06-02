# 智能客服系统

基于 RAG（检索增强生成）的智能客服问答系统，支持多轮对话、流式输出、知识库管理。

## 技术栈

| 组件 | 选型 |
|------|------|
| 框架 | FastAPI |
| LLM | DeepSeek Chat |
| 向量库 | ChromaDB + ONNX MiniLM-L6-V2 |
| 前端 | 原生 HTML/CSS/JS（2个版本） |
| 部署 | Docker Compose |

## 快速启动

```bash
# 1. 配置 API Key
cp .env.example .env
# 编辑 .env，填入 OPENAI_API_KEY

# 2. 本地启动
pip install -r requirements.txt
python run.py
# → API: http://localhost:8000
# → Docs: http://localhost:8000/docs

# 3. 前端
python3 -m http.server 8080 --directory frontend
# → http://localhost:8080/

# 4. 或 Docker 部署
docker compose up -d
# → API: http://localhost:8000
# → 前端: http://localhost:8080
```

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/health` | 健康检查 |
| GET | `/ping` | Ping |
| GET | `/rag-status` | RAG 状态 |
| POST | `/api/chat` | 聊天（非流式） |
| POST | `/api/chat/stream` | 聊天（SSE 流式） |
| GET | `/api/chat/history` | 会话历史 |
| GET | `/api/chat/sessions` | 活跃会话 |
| DELETE | `/api/chat/{session_id}` | 清除会话 |
| POST | `/api/knowledge/upload` | 上传文件 |
| POST | `/api/knowledge/upload-text` | 粘贴文本 |
| POST | `/api/knowledge/upload-url` | URL 导入 |
| GET | `/api/knowledge/documents` | 文档列表 |
| GET | `/api/knowledge/sources` | 按来源聚合 |
| GET | `/api/knowledge/stats` | 统计 |
| DELETE | `/api/knowledge/{doc_id}` | 删除片段 |
| DELETE | `/api/knowledge/source/{name}` | 按来源删除 |
| DELETE | `/api/knowledge/all/clear` | 清空全部 |
| GET | `/logs` | 查询日志 |
| GET | `/logs/levels` | 日志级别分布 |

## 功能特性

- **RAG 检索**：ChromaDB + ONNX MiniLM（纯本地离线） + DeepSeek Chat
- **流式输出**：Server-Sent Events（SSE）逐 token 渲染
- **多轮对话**：内存会话管理器，支持上下文记忆
- **多格式支持**：TXT / MD / PDF / DOCX
- **文档级别管理**：按原始文件聚合、批量删除
- **语音输入**：Web Speech API（语音转文字）
- **异常处理**：全局统一 JSON 错误响应
- **Docker 部署**：docker-compose 一键启动

## 项目结构

```
.
├── app/
│   ├── api/           # API 路由
│   │   ├── chat.py    # 聊天（流式+非流式）
│   │   ├── health.py  # 健康检查 + 异常处理
│   │   ├── knowledge.py # 知识库 CRUD
│   │   └── logs.py    # 日志查询 API
│   ├── core/rag.py    # RAG 引擎核心
│   ├── models/        # Pydantic 数据模型
│   ├── services/      # 文档解析器
│   ├── utils/         # 日志工具
│   └── main.py        # 应用入口
├── frontend/
│   ├── index.html     # 完整前端（5个页面）
│   ├── chat_simple.html # 简化聊天版
│   └── config.js      # API 配置
├── deploy/            # Docker 部署脚本
├── data/              # 知识库数据
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```
