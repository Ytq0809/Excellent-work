# 企业级智能知识库问答系统 — 架构设计

## 一、系统架构总览

```
┌─────────────────────────────────────────────────────────┐
│                    用户层 (Vue3)                         │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ 管理后台 │  │ 问答界面 │  │ 知识库   │              │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘              │
└───────┼──────────────┼──────────────┼──────────────────┘
        │              │              │
┌───────┴──────────────┴──────────────┴──────────────────┐
│                  网关层 (Nginx)                         │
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
│                 业务服务层 (LangChain)                   │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │ QA Chain │  │ RAG Chain│  │ 文档处理 │              │
│  └────┬─────┘  └────┬─────┘  └────┬─────┘              │
└───────┼──────────────┼──────────────┼──────────────────┘
        │              │              │
┌───────┴──────────────┴──────────────┴──────────────────┐
│                   数据层                                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐              │
│  │  Milvus  │  │  Redis   │  │  MySQL   │              │
│  │ (向量)   │  │ (缓存)   │  │ (结构化) │              │
│  └──────────┘  └──────────┘  └──────────┘              │
└─────────────────────────────────────────────────────────┘
```

## 二、技术栈选型

| 层级 | 技术 | 选型理由 |
|------|------|---------|
| **前端** | Vue3 + Pinia + Vue Router + Axios | 响应式、组合式API、TypeScript友好 |
| **UI库** | Element Plus | 企业级组件库，成熟稳定 |
| **API层** | FastAPI | 高性能异步、自动OpenAPI文档、Pydantic校验 |
| **AI框架** | LangChain | 完善的RAG链、LCEL表达式、多种LLM适配 |
| **向量库** | Milvus | 分布式、十亿级向量检索、多索引类型 |
| **缓存** | Redis | 会话缓存、热点数据、API限流 |
| **数据库** | MySQL 8.0 | 用户、知识库元数据、会话记录 |
| **LLM** | OpenAI / 通义千问 / DeepSeek | 多供应商支持 |
| **容器化** | Docker Compose | 全服务编排、一键部署 |
| **文档处理** | Unstructured / PyMuPDF | 多格式解析 |

## 三、数据库设计

### 3.1 MySQL 表结构

**users** — 用户表
```sql
CREATE TABLE users (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(64) NOT NULL UNIQUE,
    password_hash VARCHAR(256) NOT NULL,
    email VARCHAR(128),
    role ENUM('admin','editor','viewer') DEFAULT 'viewer',
    status TINYINT DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

**knowledge_bases** — 知识库
```sql
CREATE TABLE knowledge_bases (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(128) NOT NULL,
    description TEXT,
    embedding_model VARCHAR(64) DEFAULT 'text-embedding-3-small',
    chunk_size INT DEFAULT 500,
    chunk_overlap INT DEFAULT 100,
    status TINYINT DEFAULT 1,
    created_by BIGINT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

**documents** — 文档
```sql
CREATE TABLE documents (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    knowledge_base_id BIGINT NOT NULL,
    filename VARCHAR(256) NOT NULL,
    file_type VARCHAR(32),
    file_size BIGINT,
    page_count INT DEFAULT 0,
    chunk_count INT DEFAULT 0,
    status ENUM('processing','ready','failed') DEFAULT 'processing',
    vector_ids JSON COMMENT 'Milvus 向量ID列表',
    created_by BIGINT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (knowledge_base_id) REFERENCES knowledge_bases(id) ON DELETE CASCADE
);
```

**conversations** — 会话记录
```sql
CREATE TABLE conversations (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(64) NOT NULL UNIQUE,
    user_id BIGINT,
    knowledge_base_id BIGINT,
    title VARCHAR(256) DEFAULT '新会话',
    message_count INT DEFAULT 0,
    status TINYINT DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);
```

**messages** — 消息记录
```sql
CREATE TABLE messages (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    conversation_id BIGINT NOT NULL,
    role ENUM('user','assistant','system') NOT NULL,
    content TEXT NOT NULL,
    sources JSON COMMENT '引用来源',
    tokens_used INT DEFAULT 0,
    cost DECIMAL(10,6) DEFAULT 0,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
);
```

### 3.2 Milvus Collection 设计

```python
Collection: knowledge_chunks
  Fields:
    - id: INT64 (主键, 自动生成)
    - vector: FLOAT_VECTOR (dim=1536, 使用OpenAI embedding)
    - chunk_text: VARCHAR(65535)
    - document_id: INT64
    - knowledge_base_id: INT64
    - chunk_index: INT32
    - metadata: JSON
    
Index: IVF_FLAT, nlist=1024, metric_type=IP
```

### 3.3 Redis 缓存设计

| Key Pattern | 用途 | TTL |
|------------|------|-----|
| `session:{id}` | 会话上下文窗口 | 1h |
| `doc:{id}:chunks` | 文档分块缓存 | 30min |
| `rate_limit:{ip}` | API限流 | 1s ~ 1min |
| `kb:{id}:stats` | 知识库统计 | 5min |
| `llm:cache:{hash}` | LLM结果缓存 | 1h |

## 四、RAG 流程

```
用户问题
    │
    ▼
1. 意图识别 / 问题重写 (LLM)
    │
    ▼
2. 向量检索 (Milvus - top-k=5)
    │
    ▼
3. 重排序 (Cross-Encoder Reranker)
    │
    ▼
4. 上下文组装 (含历史窗口)
    │
    ▼
5. LLM 生成回答 (含引用标注)
    │
    ▼
6. 后处理 (校验、过滤、格式化)
    │
    ▼
返回结果
```

## 五、部署架构

```
┌─────────────────────────────────────┐
│         Docker Compose              │
│  ┌──────┐ ┌──────┐ ┌──────┐       │
│  │ app  │ │ nginx │ │vue3  │       │
│  │(api) │ │(gw)   │ │(spa) │       │
│  └──┬───┘ └──────┘ └──────┘       │
│     │                               │
│  ┌──┴───┐ ┌──────┐ ┌──────┐       │
│  │mysql │ │milvus│ │redis │       │
│  └──────┘ └──────┘ └──────┘       │
└─────────────────────────────────────┘
        │
        ▼
    生产环境: 阿里云 / AWS ECS
```

## 六、项目目录结构

```
enterprise-knowledge-base/
├── backend/
│   ├── app/
│   │   ├── api/           # FastAPI 路由
│   │   │   ├── chat.py    # 对话接口
│   │   │   ├── documents.py # 文档管理
│   │   │   ├── knowledge.py # 知识库管理
│   │   │   └── admin.py   # 系统管理
│   │   ├── core/          # 核心逻辑
│   │   │   ├── rag.py     # RAG引擎
│   │   │   ├── embeddings.py # 向量化
│   │   │   ├── reranker.py   # 重排序
│   │   │   └── llm.py     # LLM适配层
│   │   ├── models/        # SQLAlchemy模型
│   │   ├── services/      # 业务服务
│   │   ├── main.py        # 入口
│   │   └── config.py      # 配置
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/              # Vue3 项目
├── deploy/                # 部署配置
│   ├── docker-compose.yml
│   ├── nginx.conf
│   └── .env
└── docs/                  # 文档
```
