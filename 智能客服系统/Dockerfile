FROM python:3.12-slim

WORKDIR /app

# 系统依赖
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl ca-certificates && \
    rm -rf /var/lib/apt/lists/*

# Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 应用代码（不包含 chroma_db 数据，通过 volume 挂载）
COPY app/ ./app/
COPY run.py .
COPY data/knowledge/ ./data/knowledge/

RUN mkdir -p ./data/chroma_db ./logs

# DeepSeek 的 base_url 在代码中硬编码，只需 API Key
ENV MODEL_NAME=deepseek-chat

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
