# 项目概要

基于 RAG（检索增强生成）的智能客服问答系统。

## 技术栈
- **后端**: FastAPI + LangChain
- **向量库**: ChromaDB（本地离线）
- **Embedding**: ONNX MiniLM-L6-V2（纯本地）
- **LLM**: DeepSeek Chat
- **前端**: 原生 HTML/CSS/JS
- **部署**: Docker Compose

## 核心功能
- RAG 检索增强生成
- SSE 流式输出（打字机效果）
- 多轮对话上下文记忆
- 多格式文档解析（TXT/MD/PDF/DOCX）
- 语音输入（Web Speech API）
- 日志追踪查询

详见 [README.md](README.md) 获取完整文档。
