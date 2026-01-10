from flask import Flask, render_template, request, jsonify, send_file, Response, stream_with_context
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
    from .vector_search import vector_search
except ImportError:
    from search import search_documents, get_document_by_path, get_documents_by_category
    from template_filters import get_file_icon, highlight_text, get_file_category
    from vector_search import vector_search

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
            api_key = data.get('api_key', '').strip()  # 用户提供的API key（可选）
            
            if not query:
                return jsonify({
                    'success': False,
                    'error': '查询内容不能为空'
                }), 400
            
            # 执行RAG搜索（检索10个文档，LLM筛选后返回最多5个相关文档）
            # 如果提供了API key，使用它；否则使用环境变量中的API key
            result = rag_engine.rag_search(
                query=query,
                conversation_history=conversation_history,
                top_k=10,  # 检索10个，LLM自我反思后筛选出最多5个相关文档
                api_key=api_key if api_key else None  # 传递API key（如果提供）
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

    @app.route('/api/ai/search/stream', methods=['POST'])
    def api_ai_search_stream():
        """AI搜索流式API接口（仅流式返回回答文本）"""
        try:
            data = request.get_json() or {}
            query = data.get('query', '').strip()
            conversation_history = data.get('history', [])  # 对话历史
            api_key = data.get('api_key', '').strip()  # 用户提供的API key（可选）

            if not query:
                return jsonify({
                    'success': False,
                    'error': '查询内容不能为空'
                }), 400

            def generate():
                for chunk in rag_engine.rag_search_stream(
                    query=query,
                    conversation_history=conversation_history,
                    top_k=10,
                    api_key=api_key if api_key else None
                ):
                    if not isinstance(chunk, str):
                        continue
                    # 直接把文本流给前端
                    yield chunk

            return Response(stream_with_context(generate()), mimetype='text/plain; charset=utf-8')

        except Exception as e:
            import traceback
            print(f"AI流式搜索错误: {e}")
            print(traceback.format_exc())
            return jsonify({
                'success': False,
                'error': f'服务器错误: {str(e)}'
            }), 500

    @app.route('/api/ai/docs', methods=['POST'])
    def api_ai_docs():
        """仅返回相关文档列表（不生成回答），用于流式回答结束后快速展示文档"""
        try:
            data = request.get_json() or {}
            query = data.get('query', '').strip()
            top_k = int(data.get('top_k', 10))

            if not query:
                return jsonify({
                    'success': False,
                    'error': '查询内容不能为空'
                }), 400

            # 直接使用 RAGEngine 的检索入口（内部已接入 Hybrid Search + Reranker）
            documents = rag_engine.retrieve_documents(query, top_k=top_k)

            return jsonify({
                'success': True,
                'query': query,
                'documents': documents
            })
        except Exception as e:
            import traceback
            print(f"AI文档检索错误: {e}")
            print(traceback.format_exc())
            return jsonify({
                'success': False,
                'error': f'服务器错误: {str(e)}'
            }), 500
    
    @app.route('/api/categories', methods=['GET'])
    def api_categories():
        """获取所有文件分类（分组格式）"""
        try:
            category_groups = get_category_groups()
            # 计算总数
            total_count = sum(len(group['categories']) for group in category_groups.values())
            # 返回格式：分组结构
            return jsonify({
                'success': True,
                'groups': category_groups,
                'total_count': total_count
            })
        except Exception as e:
            return jsonify({
                'success': False,
                'error': str(e)
            }), 500
    
    @app.route('/categories', methods=['GET'])
    def categories_page():
        """分类列表页面"""
        category_groups = get_category_groups()
        # 计算总数
        total_count = sum(len(group['categories']) for group in category_groups.values())
        return render_template('categories_list.html', category_groups=category_groups, total_count=total_count)
    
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
    """加载分类名称映射（英文->中文）- 仅保留cache中实际存在的分类"""
    import json
    mapping_file = os.path.join(project_root, 'jxjs.json')
    
    # 获取实际存在的分类
    cache_dir = os.path.abspath(LOCAL_CACHE_DIR)
    existing_categories = set()
    if os.path.exists(cache_dir):
        for item in os.listdir(cache_dir):
            item_path = os.path.join(cache_dir, item)
            if os.path.isdir(item_path):
                existing_categories.add(item)
    
    # 创建分组映射结构（仅包含实际存在的分类）
    category_groups = {
        "education": {
            "teach": "本科生教育",
            "grad": "研究生院",
            "gradschool": "研究生教育",
            "young": "少年班学院"
        },
        "schools_departments": {
            "auto": "自动化系",
            "bio": "生命科学学院",
            "biomed": "生命科学与医学部",
            "bme": "生物医学工程学院",
            "cs": "计算机科学与技术学院",
            "eap": "工程与应用物理系",
            "eeis": "电子工程与信息科学系",
            "eng": "工程科学学院",
            "ese": "环境科学与工程系",
            "ess": "地球和空间科学学院",
            "hsss": "人文与社会科学学院",
            "imr": "材料科学与工程学院（科教融合学院）",
            "marx": "马克思主义学院",
            "math": "数学科学学院",
            "mech": "近代力学系",
            "micro": "微电子学院",
            "mphy": "近代物理系",
            "pas": "公共事务学院",
            "phys": "物理系",
            "physics": "物理学院",
            "pmpi": "精密机械与精密仪器系",
            "saids": "人工智能与数据科学学院",
            "scms": "化学与材料科学学院",
            "see": "国家卓越工程师学院",
            "ses": "工程科学学院",
            "sist": "信息科学技术学院",
            "sme": "微电子学院",
            "snst": "核科学技术学院",
            "som": "管理学院",
            "sse": "软件学院",
            "sts": "科技哲学系",
            "tsee": "热科学和能源工程系"
        },
        "institutes_platforms": {
            "advanced": "先进技术研究院",
            "env": "环境科学与光电技术学院（科教融合学院）",
            "pmo": "天文与空间科学学院（科教融合学院）",
            "set": "未来技术学院",
            "suzhou": "苏州高等研究院"
        },
        "administration": {
            "finance": "财务处",
            "zhb": "综合保障部",
            "zhc": "紫金港"
        },
        "infrastructure_support": {
            "ispc": "信息科学实验中心",
            "net": "网络信息中心",
            "press": "出版社",
            "safetyse": "安全科学与工程系"
        },
        "public_media": {}
    }
    
    # 过滤：只保留实际存在的分类
    filtered_groups = {}
    for group_id, group_mapping in category_groups.items():
        filtered_group = {k: v for k, v in group_mapping.items() if k in existing_categories}
        if filtered_group:
            filtered_groups[group_id] = filtered_group
    
    # 创建扁平化的映射（用于向后兼容）
    category_mapping = {}
    for group in filtered_groups.values():
        category_mapping.update(group)
    
    return category_mapping


def get_category_groups():
    """获取分组后的分类（带中文名称）"""
    category_groups = {
        "education": {
            "name": "教育教学",
            "categories": []
        },
        "schools_departments": {
            "name": "院系部门",
            "categories": []
        },
        "institutes_platforms": {
            "name": "研究院所",
            "categories": []
        },
        "administration": {
            "name": "行政管理部门",
            "categories": []
        },
        "infrastructure_support": {
            "name": "基础设施与支撑",
            "categories": []
        },
        "public_media": {
            "name": "公共媒体",
            "categories": []
        }
    }
    
    # 定义分组映射（仅包含cache中实际存在的分类）
    groups_mapping = {
        "education": {
            "teach": "本科生教育",
            "grad": "研究生院",
            "gradschool": "研究生教育",
            "young": "少年班学院"
        },
        "schools_departments": {
            "auto": "自动化系",
            "bio": "生命科学学院",
            "biomed": "生命科学与医学部",
            "bme": "生物医学工程学院",
            "cs": "计算机科学与技术学院",
            "eap": "工程与应用物理系",
            "eeis": "电子工程与信息科学系",
            "eng": "工程科学学院",
            "ese": "环境科学与工程系",
            "ess": "地球和空间科学学院",
            "hsss": "人文与社会科学学院",
            "imr": "材料科学与工程学院（科教融合学院）",
            "marx": "马克思主义学院",
            "math": "数学科学学院",
            "mech": "近代力学系",
            "micro": "微电子学院",
            "mphy": "近代物理系",
            "pas": "公共事务学院",
            "phys": "物理系",
            "physics": "物理学院",
            "pmpi": "精密机械与精密仪器系",
            "saids": "人工智能与数据科学学院",
            "scms": "化学与材料科学学院",
            "see": "国家卓越工程师学院",
            "ses": "工程科学学院",
            "sist": "信息科学技术学院",
            "sme": "微电子学院",
            "snst": "核科学技术学院",
            "som": "管理学院",
            "sse": "软件学院",
            "sts": "科技哲学系",
            "tsee": "热科学和能源工程系"
        },
        "institutes_platforms": {
            "advanced": "先进技术研究院",
            "env": "环境科学与光电技术学院（科教融合学院）",
            "pmo": "天文与空间科学学院（科教融合学院）",
            "set": "未来技术学院",
            "suzhou": "苏州高等研究院"
        },
        "administration": {
            "finance": "财务处",
            "zhb": "综合保障部",
            "zhc": "紫金港"
        },
        "infrastructure_support": {
            "ispc": "信息科学实验中心",
            "net": "网络信息中心",
            "press": "出版社",
            "safetyse": "安全科学与工程系"
        },
        "public_media": {}
    }
    
    cache_dir = os.path.abspath(LOCAL_CACHE_DIR)
    
    if os.path.exists(cache_dir):
        # 获取所有存在的分类目录
        existing_categories = set()
        for item in os.listdir(cache_dir):
            item_path = os.path.join(cache_dir, item)
            if os.path.isdir(item_path):
                existing_categories.add(item)
        
        # 按分组组织分类
        for group_id, group_mapping in groups_mapping.items():
            for en_name, zh_name in group_mapping.items():
                if en_name in existing_categories:
                    category_groups[group_id]["categories"].append({
                        'en_name': en_name,
                        'zh_name': zh_name
                    })
            # 对每个分组内的分类按中文名称排序
            category_groups[group_id]["categories"].sort(key=lambda x: x['zh_name'])
    
    # 过滤掉空的分组
    result = {}
    for group_id, group_data in category_groups.items():
        if group_data["categories"]:
            result[group_id] = group_data
    
    return result


def get_all_categories():
    """获取所有文件分类（带中文名称）- 扁平化列表（用于向后兼容）"""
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

