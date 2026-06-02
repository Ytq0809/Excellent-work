#!/usr/bin/env python3
"""
客服问答系统启动脚本
"""
import os
import sys
import uvicorn
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

def check_environment():
    """检查环境配置"""
    required_vars = ["OPENAI_API_KEY"]
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print("❌ 缺少必要的环境变量:")
        for var in missing_vars:
            print(f"  - {var}")
        print("\n请复制 .env.example 为 .env 并填写必要的配置")
        return False
    
    # 检查OpenAI API密钥格式
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key == "your_openai_api_key_here" or not api_key.startswith("sk-"):
        print("⚠️  请设置有效的 OpenAI API 密钥")
        print("获取地址: https://platform.openai.com/api-keys")
        return False
    
    return True

def create_directories():
    """创建必要的目录"""
    directories = [
        "./data/chroma_db",
        "./data/knowledge",
        "./logs"
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"✅ 目录已创建: {directory}")

def main():
    """主函数"""
    print("=" * 50)
    print("客服问答系统启动")
    print("=" * 50)
    
    # 检查环境
    if not check_environment():
        sys.exit(1)
    
    # 创建目录
    create_directories()
    
    # 获取配置
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    debug = os.getenv("DEBUG", "true").lower() == "true"
    
    print(f"\n📡 服务器配置:")
    print(f"  - 主机: {host}")
    print(f"  - 端口: {port}")
    print(f"  - 调试模式: {debug}")
    print(f"  - 模型: {os.getenv('MODEL_NAME', 'gpt-3.5-turbo')}")
    print(f"  - 嵌入模型: {os.getenv('EMBEDDING_MODEL', 'text-embedding-3-small')}")
    
    print("\n🚀 启动服务...")
    print(f"📚 API文档: http://{host}:{port}/docs")
    print(f"📖 ReDoc文档: http://{host}:{port}/redoc")
    print("\n按 Ctrl+C 停止服务")
    print("=" * 50)
    
    # 启动服务
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=debug,
        log_level="info"
    )

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 服务已停止")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ 启动失败: {e}")
        sys.exit(1)