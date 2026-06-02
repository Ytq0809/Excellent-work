#!/bin/bash
# 企业级智能知识库问答系统 — 一键部署脚本
set -e

echo "=========================================="
echo "  🚀 企业智能知识库问答系统 部署脚本"
echo "=========================================="

# 颜色
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# 检查 Docker
if ! command -v docker &> /dev/null; then
    echo -e "${RED}❌ 请先安装 Docker${NC}"
    exit 1
fi

if ! command -v docker-compose &> /dev/null; then
    echo -e "${RED}❌ 请先安装 Docker Compose${NC}"
    exit 1
fi

# 检查 .env
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
ENV_FILE="$SCRIPT_DIR/deploy/.env"

if [ ! -f "$ENV_FILE" ]; then
    echo -e "${YELLOW}⚠️  .env 文件不存在，使用默认配置${NC}"
    echo "注意: 默认 LLM API Key 不可用，请编辑 deploy/.env 填入真实 Key"
fi

cd "$SCRIPT_DIR"

echo ""
echo -e "${GREEN}1️⃣  拉取镜像并启动所有服务...${NC}"
docker-compose -f deploy/docker-compose.yml pull
docker-compose -f deploy/docker-compose.yml up -d

echo ""
echo -e "${GREEN}2️⃣  等待服务就绪...${NC}"
echo "   等待 MySQL、Redis、Milvus 启动 (约 30-60 秒)..."

# 等待 API 就绪
for i in $(seq 1 30); do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo -e "${GREEN}   ✅ API 已就绪${NC}"
        break
    fi
    sleep 3
    echo "   等待中... ($i/30)"
done

echo ""
echo "=========================================="
echo -e "${GREEN}  ✅ 部署完成!${NC}"
echo "=========================================="
echo ""
echo "  🌐 访问地址:"
echo "     http://localhost           (前端 + API)"
echo "     http://localhost/docs      (API 文档)"
echo "     http://localhost:8000      (后端直连)"
echo ""
echo "  📦 服务状态:"
docker-compose -f deploy/docker-compose.yml ps
echo ""
echo "  📋 常用命令:"
echo "     docker-compose -f deploy/docker-compose.yml logs -f api    # 查看API日志"
echo "     docker-compose -f deploy/docker-compose.yml restart api    # 重启API"
echo "     docker-compose -f deploy/docker-compose.yml down           # 停止所有服务"
echo "     docker-compose -f deploy/docker-compose.yml up -d          # 重新启动"
echo ""
echo "  ⚠️  注意: 如果未配置 LLM API Key，请编辑 deploy/.env 填入后重启:"
echo "     docker-compose -f deploy/docker-compose.yml restart api"
echo "=========================================="
