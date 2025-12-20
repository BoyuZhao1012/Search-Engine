from flask import Flask, render_template, request, jsonify
import os
import sys

# 添加项目根目录到 Python 路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 使用相对导入或直接导入同目录模块
try:
    # 尝试相对导入（作为包的一部分时）
    from .search import search_documents
    from .template_filters import get_file_icon, highlight_text
except ImportError:
    # 如果相对导入失败，使用直接导入（直接运行脚本时）
    from search import search_documents
    from template_filters import get_file_icon, highlight_text

from database.const import SEARCH_TOP_K

# 获取当前文件所在目录（app 目录）
basedir = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__,
            template_folder=os.path.join(basedir, 'templates'),
            static_folder=os.path.join(basedir, 'static'))

# 注册模板过滤器
app.jinja_env.filters['get_file_icon'] = get_file_icon
app.jinja_env.filters['highlight_text'] = highlight_text

@app.route('/')
def index():
    """首页：显示搜索界面"""
    return render_template('index.html')

@app.route('/search', methods=['GET', 'POST'])
def search():
    """搜索页面：显示搜索结果"""
    query = request.args.get('q', '').strip() if request.method == 'GET' else request.form.get('q', '').strip()
    limit = int(request.args.get('limit', SEARCH_TOP_K)) if request.method == 'GET' else int(request.form.get('limit', SEARCH_TOP_K))
    # 如果查询关键词为空...
    if not query:
        return render_template('index.html', error='请输入搜索关键词')
    
    # 执行搜索
    results = search_documents(query, limit)
    
    return render_template('search_results.html', 
                         query=query, 
                         results=results, 
                         total=len(results))

@app.route('/api/search', methods=['GET', 'POST'])
def api_search():
    """搜索 API 接口（JSON 格式）"""
    try:
        # 获取查询参数
        if request.method == 'GET':
            query = request.args.get('q', '').strip()
            limit = int(request.args.get('limit', SEARCH_TOP_K))
        else:
            data = request.get_json() or {}
            query = data.get('query', '').strip()
            limit = int(data.get('limit', SEARCH_TOP_K))
        
        if not query:
            return jsonify({
                'success': False,
                'error': '查询关键词不能为空'
            }), 400
        
        # 执行搜索
        results = search_documents(query, limit)
        
        return jsonify({
            'success': True,
            'query': query,
            'total': len(results),
            'results': results
        })
    
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/health', methods=['GET'])
def health():
    """健康检查接口"""
    return jsonify({
        'status': 'ok',
        'message': 'Search Engine API is running'
    })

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
