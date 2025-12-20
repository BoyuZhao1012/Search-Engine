from flask import Flask
import os
import sys

# 添加项目根目录到 Python 路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 获取当前文件所在目录（app 目录）
basedir = os.path.dirname(os.path.abspath(__file__))

def create_app():
    """创建并配置 Flask 应用"""
    app = Flask(__name__,
                template_folder=os.path.join(basedir, 'templates'),
                static_folder=os.path.join(basedir, 'static'))
    
    # 先注册模板过滤器（在注册路由之前）
    try:
        from app.template_filters import get_file_icon, highlight_text, get_file_category, get_file_category_en
    except ImportError:
        from template_filters import get_file_icon, highlight_text, get_file_category, get_file_category_en
    
    # 注册为过滤器（使用管道符语法）
    app.jinja_env.filters['get_file_icon'] = get_file_icon
    app.jinja_env.filters['get_file_category'] = get_file_category
    app.jinja_env.filters['get_file_category_en'] = get_file_category_en
    
    # highlight_text 需要特殊处理，因为它需要两个参数
    # 创建一个包装函数来支持管道符语法
    def highlight_text_filter(text, query=''):
        return highlight_text(text, query)
    
    app.jinja_env.filters['highlight_text'] = highlight_text_filter
    
    # 同时注册为全局函数（支持函数调用语法）
    app.jinja_env.globals['get_file_icon'] = get_file_icon
    app.jinja_env.globals['highlight_text'] = highlight_text
    app.jinja_env.globals['get_file_category'] = get_file_category
    app.jinja_env.globals['get_file_category_en'] = get_file_category_en
    
    # 注册路由
    from app.routes import register_routes
    register_routes(app)
    
    return app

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
