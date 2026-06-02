#!/usr/bin/env python3
"""
RAG系统测试脚本
"""
import os
import sys
from dotenv import load_dotenv
from langchain.schema import Document

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 加载环境变量
load_dotenv()

def test_rag_system():
    """测试RAG系统"""
    print("🧪 测试RAG系统...")
    
    # 检查OpenAI API密钥
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        print("❌ 请先设置有效的 OpenAI API 密钥")
        print("  1. 复制 .env.example 为 .env")
        print("  2. 编辑 .env 文件，设置 OPENAI_API_KEY")
        print("  3. 获取API密钥: https://platform.openai.com/api-keys")
        return False
    
    try:
        # 导入RAG系统
        from app.core.rag import RAGSystem
        
        # 创建RAG系统实例
        print("🔧 创建RAG系统实例...")
        rag = RAGSystem()
        
        # 初始化系统
        print("⚙️  初始化RAG系统...")
        rag.initialize()
        
        # 创建测试文档
        print("📄 创建测试文档...")
        test_docs = [
            Document(
                page_content="我们的产品支持智能问答功能，可以自动回答客户问题。",
                metadata={"source": "test", "type": "feature"}
            ),
            Document(
                page_content="系统支持多种文件格式，包括PDF、TXT和Markdown。",
                metadata={"source": "test", "type": "format"}
            ),
            Document(
                page_content="客服系统响应时间通常在3秒以内，保证良好的用户体验。",
                metadata={"source": "test", "type": "performance"}
            )
        ]
        
        # 添加文档到知识库
        print("📚 添加文档到知识库...")
        count = rag.add_documents(test_docs)
        print(f"✅ 成功添加 {count} 个文档片段")
        
        # 测试查询
        print("\n🤖 测试查询功能...")
        
        test_questions = [
            "你们的产品有什么功能？",
            "支持哪些文件格式？",
            "系统响应时间是多少？"
        ]
        
        for question in test_questions:
            print(f"\n❓ 问题: {question}")
            try:
                result = rag.query(question)
                print(f"💡 回答: {result['answer'][:100]}...")
                print(f"📎 来源: {len(result['sources'])} 个相关文档")
            except Exception as e:
                print(f"❌ 查询失败: {e}")
        
        # 获取文档数量
        doc_count = rag.get_document_count()
        print(f"\n📊 知识库文档总数: {doc_count}")
        
        print("\n✅ RAG系统测试完成！")
        return True
        
    except ImportError as e:
        print(f"❌ 导入失败: {e}")
        print("请确保已安装所有依赖: pip install -r requirements.txt")
        return False
    except Exception as e:
        print(f"❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_api_server():
    """测试API服务器"""
    print("\n" + "="*50)
    print("🌐 测试API服务器...")
    
    try:
        import requests
        import time
        
        # 启动服务器（在后台）
        print("🚀 启动服务器...")
        import subprocess
        import threading
        
        def run_server():
            subprocess.run([
                sys.executable, "run.py"
            ], capture_output=True)
        
        server_thread = threading.Thread(target=run_server, daemon=True)
        server_thread.start()
        
        # 等待服务器启动
        print("⏳ 等待服务器启动...")
        time.sleep(5)
        
        # 测试健康检查
        print("🩺 测试健康检查...")
        try:
            response = requests.get("http://localhost:8000/health", timeout=10)
            if response.status_code == 200:
                print(f"✅ 健康检查通过: {response.json()}")
            else:
                print(f"❌ 健康检查失败: {response.status_code}")
        except requests.exceptions.ConnectionError:
            print("❌ 无法连接到服务器")
        
        print("\n📚 API文档地址:")
        print("  - Swagger UI: http://localhost:8000/docs")
        print("  - ReDoc: http://localhost:8000/redoc")
        
    except ImportError:
        print("❌ 需要安装requests库: pip install requests")
    except Exception as e:
        print(f"❌ API测试失败: {e}")

if __name__ == "__main__":
    print("="*50)
    print("客服问答系统测试")
    print("="*50)
    
    # 测试RAG系统
    if test_rag_system():
        # 询问是否测试API服务器
        print("\n" + "="*50)
        choice = input("是否测试API服务器？(y/n): ").strip().lower()
        if choice == 'y':
            test_api_server()
    
    print("\n" + "="*50)
    print("测试完成！")
    print("="*50)