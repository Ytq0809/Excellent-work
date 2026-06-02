# =================================================
# 智能客服系统 — Docker 部署脚本
# 前提: 安装 Docker + Docker Compose
# 使用: bash deploy/deploy.sh
# =================================================
set -e

echo "================================================"
echo "  智能客服系统 — Docker 部署"
echo "================================================"

# 检查 Docker
if ! command -v docker &> /dev/null; then
    echo "❌ 请先安装 Docker: https://docs.docker.com/engine/install/"
    exit 1
fi

# 检查 API Key
if [ -z "$OPENAI_API_KEY" ]; then
    if [ -f .env ]; then
        export $(grep -v '^#' .env | xargs)
    fi
fi

if [ -z "$OPENAI_API_KEY" ]; then
    echo "⚠️  OPENAI_API_KEY 未设置"
    echo "   请在 docker-compose.yml 中设置或创建 .env 文件:"
    echo "   echo 'OPENAI_API_KEY=your-key' > .env"
    echo ""
    read -p "是否继续? (y/N) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo ""
echo "📦 构建镜像..."
docker compose build

echo ""
echo "🚀 启动服务..."
docker compose up -d

echo ""
echo "⏳ 等待服务就绪..."
sleep 5

# 检查服务状态
if curl -sf http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ API 服务: http://localhost:8000 (健康)"
else
    echo "⚠️  API 服务: http://localhost:8000 (启动中...)"
fi

if curl -sf -o /dev/null http://localhost:8080/ > /dev/null 2>&1; then
    echo "✅ 前端界面: http://localhost:8080/"
else
    echo "⚠️  前端界面: http://localhost:8080/ (启动中...)"
fi

echo ""
echo "📚 文档: http://localhost:8000/docs"
echo ""
echo "================================================"
echo "  部署完成! 使用以下命令管理:"
echo "  docker compose logs -f   查看日志"
echo "  docker compose down      停止服务"
echo "  docker compose pull      更新镜像"
echo "================================================"
