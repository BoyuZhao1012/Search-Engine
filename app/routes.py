from flask import Flask, render_template, request, jsonify, send_file
import os
import sys
import mimetypes
import urllib.parse

# 添加项目根目录到 Python 路径
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# 使用相对导入或直接导入同目录模块
try:
    from .search import search_documents, get_document_by_path, get_documents_by_category
    from .template_filters import get_file_icon, highlight_text, get_file_category
except ImportError:
    from search import search_documents, get_document_by_path, get_documents_by_category
    from template_filters import get_file_icon, highlight_text, get_file_category

from database.const import SEARCH_TOP_K, LOCAL_CACHE_DIR

# 导入RAG模块
try:
    from app.rag import rag_engine
except ImportError:
    try:
        from .rag import rag_engine
    except ImportError:
        from rag import rag_engine

def register_routes(app: Flask):
    """注册所有路由"""
    
    # 模板过滤器已在 create_app() 中注册，这里不需要重复注册
    # 但为了确保，再次注册（不会覆盖，只是确保存在）
    try:
        from .template_filters import get_file_category_en
    except ImportError:
        from template_filters import get_file_category_en
    
    if 'get_file_icon' not in app.jinja_env.filters:
        app.jinja_env.filters['get_file_icon'] = get_file_icon
    if 'highlight_text' not in app.jinja_env.filters:
        app.jinja_env.filters['highlight_text'] = highlight_text
    if 'get_file_category' not in app.jinja_env.filters:
        app.jinja_env.filters['get_file_category'] = get_file_category
    if 'get_file_category_en' not in app.jinja_env.filters:
        app.jinja_env.filters['get_file_category_en'] = get_file_category_en
    
    @app.route('/')
    def index():
        """首页：显示搜索界面"""
        return render_template('index.html')
    
    @app.route('/ai-search')
    def ai_search():
        """AI搜索页面"""
        return render_template('ai_search.html')
    
    @app.route('/search', methods=['GET', 'POST'])
    def search():
        """搜索页面：显示搜索结果（支持分页）"""
        query = request.args.get('q', '').strip() if request.method == 'GET' else request.form.get('q', '').strip()
        page = int(request.args.get('page', 1)) if request.method == 'GET' else int(request.form.get('page', 1))
        per_page = 10  # 每页显示10条
        
        if not query:
            return render_template('index.html', error='请输入搜索关键词')
        
        # 执行搜索（支持分页）
        search_result = search_documents(query, page=page, per_page=per_page)
        
        return render_template('search_results.html', 
                             query=query, 
                             results=search_result['results'], 
                             total=search_result['total'],
                             page=search_result['page'],
                             per_page=search_result['per_page'],
                             pages=search_result['pages'])
    
    @app.route('/api/search', methods=['GET', 'POST'])
    def api_search():
        """搜索 API 接口（JSON 格式，支持分页）"""
        try:
            # 获取查询参数
            if request.method == 'GET':
                query = request.args.get('q', '').strip()
                page = int(request.args.get('page', 1))
                per_page = int(request.args.get('per_page', 10))
            else:
                data = request.get_json() or {}
                query = data.get('query', '').strip()
                page = int(data.get('page', 1))
                per_page = int(data.get('per_page', 10))
            
            if not query:
                return jsonify({
                    'success': False,
                    'error': '查询关键词不能为空'
                }), 400
            
            # 执行搜索（支持分页）
            search_result = search_documents(query, page=page, per_page=per_page)
            
            return jsonify({
                'success': True,
                'query': query,
                'total': search_result['total'],
                'page': search_result['page'],
                'per_page': search_result['per_page'],
                'pages': search_result['pages'],
                'results': search_result['results']
            })
        
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    @app.route('/api/ai/search', methods=['POST'])
    def api_ai_search():
        """AI搜索API接口（RAG）"""
        try:
            data = request.get_json() or {}
            query = data.get('query', '').strip()
            conversation_history = data.get('history', [])  # 对话历史
            
            if not query:
                return jsonify({
                    'success': False,
                    'error': '查询内容不能为空'
                }), 400
            
            # 执行RAG搜索（检索10个文档，LLM筛选后返回最多5个相关文档）
            result = rag_engine.rag_search(
                query=query,
                conversation_history=conversation_history,
                top_k=10  # 检索10个，LLM自我反思后筛选出最多5个相关文档
            )
            
            # 确保返回的数据结构完整
            return jsonify({
                'success': True,
                'answer': result.get('answer', '抱歉，无法生成回答。'),
                'sources': result.get('sources', []),
                'documents': result.get('documents', []),
                'query': result.get('query', query)
            })
        
        except Exception as e:
            import traceback
            print(f"AI搜索错误: {e}")
            print(traceback.format_exc())
            return jsonify({
                'success': False,
                'error': f'服务器错误: {str(e)}'
            }), 500
    
    @app.route('/api/categories', methods=['GET'])
    def api_categories():
        """获取所有文件分类（带中文名称）"""
        try:
            categories = get_all_categories()
            # 返回格式：列表，每个元素包含 en_name 和 zh_name
            return jsonify({
                'success': True,
                'categories': categories
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    @app.route('/categories', methods=['GET'])
    def categories_page():
        """分类列表页面"""
        categories = get_all_categories()
        return render_template('categories_list.html', categories=categories)
    
    @app.route('/category/<category>', methods=['GET'])
    def category_page(category):
        """按分类显示文档（支持分页）"""
        page = int(request.args.get('page', 1))
        per_page = 10  # 每页显示10条
        
        try:
            # 获取中文名称
            mapping = load_category_mapping()
            category_zh = mapping.get(category, category)
            
            # 获取分类文档（支持分页）
            category_result = get_documents_by_category(category, page=page, per_page=per_page)
            
            return render_template('category_results.html',
                                 category=category,  # 英文名（用于内部处理）
                                 category_zh=category_zh,  # 中文名（用于显示）
                                 results=category_result['results'],
                                 total=category_result['total'],
                                 page=category_result['page'],
                                 per_page=category_result['per_page'],
                                 pages=category_result['pages'])
        except Exception as e:
            return render_template('index.html', error=f'获取分类文档失败: {str(e)}')
    
    @app.route('/api/category/<category>', methods=['GET'])
    def api_category(category):
        """按分类获取文档 API（支持分页）"""
        try:
            page = int(request.args.get('page', 1))
            per_page = int(request.args.get('per_page', 10))
            
            # 获取中文名称
            mapping = load_category_mapping()
            category_zh = mapping.get(category, category)
            
            # 获取分类文档（支持分页）
            category_result = get_documents_by_category(category, page=page, per_page=per_page)
            
            return jsonify({
                'success': True,
                'category': category,  # 英文名
                'category_zh': category_zh,  # 中文名
                'total': category_result['total'],
                'page': category_result['page'],
                'per_page': category_result['per_page'],
                'pages': category_result['pages'],
                'results': category_result['results']
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    @app.route('/preview/<path:file_path>', methods=['GET'])
    def preview_file(file_path):
        """文件预览"""
        try:
            # 解码文件路径（URL 编码的路径）
            import urllib.parse
            file_path = urllib.parse.unquote(file_path.replace('|', '/'))
            
            # 如果路径是绝对路径，直接使用；否则相对于 cache 目录
            if os.path.isabs(file_path):
                full_path = file_path
            else:
                full_path = os.path.abspath(os.path.join(LOCAL_CACHE_DIR, file_path))
            
            cache_dir = os.path.abspath(LOCAL_CACHE_DIR)
            
            # 安全检查：确保路径在允许的目录内
            if not full_path.startswith(cache_dir):
                return jsonify({'error': '非法路径'}), 403
            
            if not os.path.exists(full_path):
                return jsonify({'error': '文件不存在'}), 404
            
            # 获取文件信息
            file_ext = os.path.splitext(full_path)[1].lower()
            
            # 根据文件类型返回不同内容
            if file_ext in ['.txt', '.md']:
                # 文本文件：直接显示内容
                with open(full_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                return render_template('preview_text.html', 
                                     file_path=file_path,
                                     file_name=os.path.basename(full_path),
                                     content=content)
            
            elif file_ext in ['.pdf']:
                # PDF 文件：返回预览页面（需要浏览器支持）
                return render_template('preview_pdf.html',
                                     file_path=file_path,
                                     file_name=os.path.basename(full_path))
            
            elif file_ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp']:
                # 图片文件：直接显示
                return send_file(full_path, mimetype=mimetypes.guess_type(full_path)[0])
            
            else:
                # 其他文件：显示文件信息
                file_size = os.path.getsize(full_path)
                return render_template('preview_info.html',
                                     file_path=file_path,
                                     file_name=os.path.basename(full_path),
                                     file_size=file_size,
                                     file_ext=file_ext)
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/download/<path:file_path>', methods=['GET'])
    def download_file(file_path):
        """文件下载"""
        try:
            # 解码文件路径
            import urllib.parse
            file_path = urllib.parse.unquote(file_path.replace('|', '/'))
            
            # 如果路径是绝对路径，直接使用；否则相对于 cache 目录
            if os.path.isabs(file_path):
                full_path = file_path
            else:
                full_path = os.path.abspath(os.path.join(LOCAL_CACHE_DIR, file_path))
            
            cache_dir = os.path.abspath(LOCAL_CACHE_DIR)
            
            # 安全检查
            if not full_path.startswith(cache_dir):
                return jsonify({'error': '非法路径'}), 403
            
            if not os.path.exists(full_path):
                return jsonify({'error': '文件不存在'}), 404
            
            # 发送文件
            return send_file(
                full_path,
                as_attachment=True,
                download_name=os.path.basename(full_path),
                mimetype=mimetypes.guess_type(full_path)[0]
            )
        
        except Exception as e:
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/file/<path:file_path>', methods=['GET'])
    def api_file_info(file_path):
        """获取文件信息 API"""
        try:
            import urllib.parse
            file_path = urllib.parse.unquote(file_path.replace('|', '/'))
            
            # 如果路径是绝对路径，直接使用；否则相对于 cache 目录
            if os.path.isabs(file_path):
                full_path = file_path
            else:
                full_path = os.path.abspath(os.path.join(LOCAL_CACHE_DIR, file_path))
            
            cache_dir = os.path.abspath(LOCAL_CACHE_DIR)
            
            if not full_path.startswith(cache_dir):
                return jsonify({'error': '非法路径'}), 403
            
            if not os.path.exists(full_path):
                return jsonify({'error': '文件不存在'}), 404
            
            # 从 HBase 获取文件信息
            doc_info = get_document_by_path(full_path)
            
            file_stat = os.stat(full_path)
            
            return jsonify({
                'success': True,
                'file_name': os.path.basename(full_path),
                'file_path': file_path,
                'file_size': file_stat.st_size,
                'file_type': os.path.splitext(full_path)[1],
                'modified_time': file_stat.st_mtime,
                'keywords': doc_info.get('keywords', []) if doc_info else [],
                'high_freq_words': doc_info.get('high_freq_words', []) if doc_info else []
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


def load_category_mapping():
    """加载分类名称映射（英文->中文）"""
    import json
    mapping_file = os.path.join(project_root, 'jxjs.json')
    
    if not os.path.exists(mapping_file):
        return {}
    
    try:
        # 创建反向映射：从 URL 或路径中提取关键词，映射到中文名称
        # 由于 cache 目录名是英文缩写，需要手动创建映射
        category_mapping = {
            # 原有映射（保留）
            'advanced': '先进技术研究院',
            'aga': '科大校友',
            'applchem': '应用化学系',
            'astro': '天文学系',
            'auto': '自动化系',
            'bio': '生命科学学院',
            'biomed': '生命科学与医学部',
            'biox': '生命科学学院',
            'bme': '生物医学工程学院',
            'bwc': '保卫处',
            'cs': '计算机科学与技术学院',
            'cybersec': '网络空间安全学院',
            'dcp': '化学物理系',
            'eap': '工程与应用物理系',
            'eeis': '电子工程与信息科学系',
            'employment': '人才招聘',
            'eng': '工程科学学院',
            'env': '环境科学与光电技术学院（科教融合学院）',
            'ese': '环境科学与工程系',
            'ess': '地球和空间科学学院',
            'fbs': '科技商学院',
            'fc': '发展规划',
            'finance': '财务处',
            'grad': '研究生院',
            'gradschool': '研究生教育',
            'hf_cas': '科学岛分院',
            'hfcas': '科学岛分院',
            'hr': '师资队伍',
            'hsss': '人文与社会科学学院',
            'hsta': '科技史与科技考古系',
            'imr': '材料科学与工程学院（科教融合学院）',
            'ispc': '信息科学实验中心',
            'jcyx': '基础医学院',
            'jwc': '教务处',
            'lcyx': '临床医学院',
            'marx': '马克思主义学院',
            'math': '数学科学学院',
            'mech': '近代力学系',
            'micro': '微电子学院',
            'mphy': '近代物理系',
            'mse': '材料科学与工程系',
            'net': '网络信息中心',
            'news': '科大新闻',
            'pas': '公共事务学院',
            'phys': '物理系',
            'physics': '物理学院',
            'pmo': '天文与空间科学学院（科教融合学院）',
            'pmpi': '精密机械与精密仪器系',
            'polymer': '高分子科学与工程系',
            'press': '出版社',
            'psy': '心理学系（筹）',
            'safetyse': '安全科学与工程系',
            'saids': '人工智能与数据科学学院',
            'scms': '化学与材料科学学院',
            'see': '国家卓越工程师学院',
            'ses': '工程科学学院',
            'set': '未来技术学院',
            'sgy': '少年班学院',
            'sibet': '生物医学工程学院（苏州）（科教融合学院）',
            'sinano': '纳米技术与纳米仿生学院（科教融合学院）',
            'sist': '信息科学技术学院',
            'sme': '微电子学院',
            'snst': '核科学技术学院',
            'som': '管理学院',
            'sse': '软件学院',
            'stc': '科技传播系',
            'sts': '科技哲学系',
            'suzhou': '苏州高等研究院',
            'teach': '本科生教育',
            'tsee': '热科学和能源工程系',
            'www_ciac': '应用化学与工程学院（科教融合学院）',
            'www_hf': '科学岛分院',
            'www_pmo': '天文与空间科学学院（科教融合学院）',
            'young': '少年班学院',
            'zhb': '综合保障部',
            'zhc': '紫金港',
            'zsb': '报考科大'
        }
        
        return category_mapping
    except Exception as e:
        print(f"加载分类映射失败: {e}")
        return {}


def get_all_categories():
    """获取所有文件分类（带中文名称）"""
    categories = []
    cache_dir = os.path.abspath(LOCAL_CACHE_DIR)
    mapping = load_category_mapping()
    
    if os.path.exists(cache_dir):
        for item in os.listdir(cache_dir):
            item_path = os.path.join(cache_dir, item)
            if os.path.isdir(item_path):
                # 获取中文名称，如果没有映射则使用英文名
                chinese_name = mapping.get(item, item)
                categories.append({
                    'en_name': item,
                    'zh_name': chinese_name
                })
    
    # 按中文名称排序
    categories.sort(key=lambda x: x['zh_name'])
    return categories

