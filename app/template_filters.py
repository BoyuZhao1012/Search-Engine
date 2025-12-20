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

def highlight_text(text, query):
    """高亮显示查询关键词"""
    if not text or not query:
        return text
    
    words = query.split()
    highlighted = text
    for word in words:
        if word:
            # 使用正则表达式进行大小写不敏感的替换
            pattern = re.compile(re.escape(word), re.IGNORECASE)
            highlighted = pattern.sub(f'<mark>{word}</mark>', highlighted)
    
    return highlighted

