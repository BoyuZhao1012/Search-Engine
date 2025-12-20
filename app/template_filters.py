"""
Jinja2 模板过滤器
"""
import re

def get_file_icon(file_name):
    """根据文件扩展名返回图标"""
    if not file_name:
        return '📄'
    
    ext = file_name.split('.')[-1].lower() if '.' in file_name else ''
    icons = {
        'pdf': '📄',
        'doc': '📝',
        'docx': '📝',
        'xls': '📊',
        'xlsx': '📊',
        'ppt': '📊',
        'pptx': '📊',
        'txt': '📃',
        'zip': '📦',
        'rar': '📦'
    }
    return icons.get(ext, '📄')

def highlight_text(text, query=''):
    """高亮显示查询关键词
    
    支持两种调用方式：
    1. 作为过滤器: {{ text | highlight_text(query) }}
    2. 作为函数: highlight_text(text, query)
    """
    if not text:
        return text
    
    if not query:
        return text
    
    words = query.split()
    highlighted = text
    for word in words:
        if word:
            # 使用正则表达式进行大小写不敏感的替换
            pattern = re.compile(re.escape(word), re.IGNORECASE)
            highlighted = pattern.sub(f'<mark>{word}</mark>', highlighted)
    
    return highlighted

def get_file_category_en(file_path):
    """根据文件路径获取分类（返回英文名称，用于URL）"""
    if not file_path:
        return 'other'
    
    import os
    from database.const import LOCAL_CACHE_DIR
    
    # 提取相对于 cache 目录的路径
    cache_dir = os.path.abspath(LOCAL_CACHE_DIR)
    abs_path = os.path.abspath(file_path)
    
    if abs_path.startswith(cache_dir):
        relative_path = os.path.relpath(abs_path, cache_dir)
        # 获取第一级目录作为分类（英文名）
        parts = relative_path.split(os.sep)
        if len(parts) > 0 and parts[0]:
            return parts[0]
    
    return 'other'


def get_file_category(file_path):
    """根据文件路径获取分类（返回中文名称，用于显示）"""
    if not file_path:
        return '其他'
    
    import os
    import sys
    from database.const import LOCAL_CACHE_DIR
    
    # 提取相对于 cache 目录的路径
    cache_dir = os.path.abspath(LOCAL_CACHE_DIR)
    abs_path = os.path.abspath(file_path)
    
    if abs_path.startswith(cache_dir):
        relative_path = os.path.relpath(abs_path, cache_dir)
        # 获取第一级目录作为分类（英文名）
        parts = relative_path.split(os.sep)
        if len(parts) > 0 and parts[0]:
            category_en = parts[0]
            
            # 加载分类映射，转换为中文名称
            try:
                # 导入 load_category_mapping 函数
                project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                if project_root not in sys.path:
                    sys.path.insert(0, project_root)
                
                try:
                    from app.routes import load_category_mapping
                except ImportError:
                    from routes import load_category_mapping
                
                mapping = load_category_mapping()
                category_zh = mapping.get(category_en, category_en)
                return category_zh
            except Exception:
                # 如果加载映射失败，返回英文名
                return category_en
    
    return '其他'

