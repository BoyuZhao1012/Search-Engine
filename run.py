#!/usr/bin/env python3
"""
启动脚本：从项目根目录运行 Flask 应用
"""
import os
from dotenv import load_dotenv

# 加载 .env 文件中的环境变量
load_dotenv()

from app.app import create_app

app = create_app()

if __name__ == '__main__':
    print("=" * 50)
    print("🚀 Flask 服务器正在启动...")
    print("=" * 50)
    print("📍 访问地址: http://localhost:5000")
    print("📍 或访问: http://127.0.0.1:5000")
    print("=" * 50)
    print("按 Ctrl+C 停止服务器")
    print("=" * 50)
    
    try:
        app.run(host='0.0.0.0', port=5000, debug=True)
    except OSError as e:
        if "Address already in use" in str(e):
            print("❌ 错误: 端口 5000 已被占用！")
            print("💡 解决方案:")
            print("   1. 关闭占用 5000 端口的程序")
            print("   2. 或修改代码中的 port=5000 为其他端口（如 5001）")
        else:
            print(f"❌ 启动失败: {e}")

