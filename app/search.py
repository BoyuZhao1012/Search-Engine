"""
搜索模块：从 HBase 中搜索文档
"""
import jieba
from typing import List, Dict
from database.hbase import USTCHBase
from database.const import SEARCH_TOP_K

def search_documents(query: str, limit: int = None, page: int = 1, per_page: int = 10) -> Dict:
    """
    搜索文档（支持分页）
    
    Args:
        query: 搜索关键词
        limit: 返回结果数量限制（已废弃，保留用于兼容）
        page: 页码（从1开始）
        per_page: 每页显示数量
    
    Returns:
        包含以下字段的字典：
        - results: 搜索结果列表
        - total: 总结果数
        - page: 当前页码
        - per_page: 每页数量
        - pages: 总页数
    """
    # 使用 jieba 分词
    query_words = set(jieba.cut(query))
    
    all_results = []
    
    try:
        with USTCHBase() as hbase:
            if not hbase.table:
                return {
                    'results': [],
                    'total': 0,
                    'page': page,
                    'per_page': per_page,
                    'pages': 0
                }
            
            # 扫描所有行（简单实现，生产环境应使用索引）
            for row_key, row_data in hbase.table.scan():
                try:
                    # 解析数据
                    file_name = row_data.get(b'info:file_name', b'').decode('utf-8', errors='ignore')
                    hdfs_path = row_data.get(b'info:hdfs_path', b'').decode('utf-8', errors='ignore')
                    keywords_str = row_data.get(b'data:keywords', b'').decode('utf-8', errors='ignore')
                    high_freq_str = row_data.get(b'data:high_freq_words', b'').decode('utf-8', errors='ignore')
                    
                    keywords = [k.strip() for k in keywords_str.split(',') if k.strip()]
                    high_freq_words = [w.strip() for w in high_freq_str.split(',') if w.strip()]
                    
                    # 计算匹配分数
                    score = calculate_score(query_words, keywords, high_freq_words, file_name, hdfs_path)
                    
                    if score > 0:
                        all_results.append({
                            'file_name': file_name,
                            'hdfs_path': hdfs_path,
                            'keywords': keywords,
                            'high_freq_words': high_freq_words,
                            'score': score,
                            'row_key': row_key.decode('utf-8', errors='ignore')
                        })
                
                except Exception as e:
                    # 跳过无法解析的行
                    continue
            
            # 按分数排序
            all_results.sort(key=lambda x: x['score'], reverse=True)
            
            # 计算分页信息
            total = len(all_results)
            pages = (total + per_page - 1) // per_page if total > 0 else 0  # 向上取整
            
            # 确保页码有效
            page = max(1, min(page, pages)) if pages > 0 else 1
            
            # 计算分页切片
            start = (page - 1) * per_page
            end = start + per_page
            paginated_results = all_results[start:end]
            
            return {
                'results': paginated_results,
                'total': total,
                'page': page,
                'per_page': per_page,
                'pages': pages
            }
    
    except Exception as e:
        # 如果 HBase 连接失败，返回空结果
        print(f"搜索错误: {e}")
        return {
            'results': [],
            'total': 0,
            'page': page,
            'per_page': per_page,
            'pages': 0
        }


def calculate_score(query_words: set, keywords: List[str], high_freq_words: List[str], file_name: str, hdfs_path: str = '') -> float:
    """
    计算文档与查询的匹配分数
    
    Args:
        query_words: 查询词集合
        keywords: 文档关键词列表
        high_freq_words: 文档高频词列表
        file_name: 文件名
    
    Returns:
        匹配分数
    """
    score = 0.0
    
    # 文件名匹配（权重最高）
    # 命中标题+10分
    file_name_lower = file_name.lower()
    for word in query_words:
        if word and word.lower() in file_name_lower:
            score += 10.0
    
    # 路径匹配（权重较高）
    # 检查路径中是否包含查询词（如 cache/marx/ 中的 "marx"）
    if hdfs_path:
        hdfs_path_lower = hdfs_path.lower()
        for word in query_words:
            if word and word.lower() in hdfs_path_lower:
                score += 8.0
    
    # 关键词匹配（权重中等）
    # 命中关键词+5分
    keywords_set = set([k.lower() for k in keywords])
    matched_keywords = query_words.intersection(keywords_set)
    score += len(matched_keywords) * 5.0
    
    # 高频词匹配（权重较低）
    # 命中高频词+1分
    high_freq_set = set([w.lower() for w in high_freq_words])
    matched_high_freq = query_words.intersection(high_freq_set)
    score += len(matched_high_freq) * 1.0
    
    return score


def get_document_by_path(file_path: str) -> Dict:
    """
    根据文件路径获取文档信息
    
    Args:
        file_path: 文件路径
    
    Returns:
        文档信息字典
    """
    try:
        with USTCHBase() as hbase:
            if not hbase.table:
                return {}
            
            row_key = file_path.encode('utf-8')
            row_data = hbase.get(row_key)
            
            if not row_data:
                return {}
            
            file_name = row_data.get(b'info:file_name', b'').decode('utf-8', errors='ignore')
            hdfs_path = row_data.get(b'info:hdfs_path', b'').decode('utf-8', errors='ignore')
            keywords_str = row_data.get(b'data:keywords', b'').decode('utf-8', errors='ignore')
            high_freq_str = row_data.get(b'data:high_freq_words', b'').decode('utf-8', errors='ignore')
            
            return {
                'file_name': file_name,
                'hdfs_path': hdfs_path,
                'keywords': [k.strip() for k in keywords_str.split(',') if k.strip()],
                'high_freq_words': [w.strip() for w in high_freq_str.split(',') if w.strip()]
            }
    except Exception as e:
        print(f"获取文档信息错误: {e}")
        return {}


def get_documents_by_category(category: str, page: int = 1, per_page: int = 10) -> Dict:
    """
    根据分类获取文档（支持分页）
    
    Args:
        category: 分类名称（对应 cache 目录下的子目录名）
        page: 页码（从1开始）
        per_page: 每页显示数量
    
    Returns:
        包含以下字段的字典：
        - results: 文档列表
        - total: 总文档数
        - page: 当前页码
        - per_page: 每页数量
        - pages: 总页数
    """
    import os
    from database.const import LOCAL_CACHE_DIR
    
    all_results = []
    category_path = os.path.join(LOCAL_CACHE_DIR, category)
    
    if not os.path.exists(category_path):
        return {
            'results': [],
            'total': 0,
            'page': page,
            'per_page': per_page,
            'pages': 0
        }
    
    try:
        with USTCHBase() as hbase:
            if not hbase.table:
                return {
                    'results': [],
                    'total': 0,
                    'page': page,
                    'per_page': per_page,
                    'pages': 0
                }
            
            # 扫描所有行，筛选出属于该分类的文档
            for row_key, row_data in hbase.table.scan():
                try:
                    hdfs_path = row_data.get(b'info:hdfs_path', b'').decode('utf-8', errors='ignore')
                    
                    # 检查路径是否属于该分类
                    # 确保路径中包含 cache/category/ 这样的结构
                    normalized_path = hdfs_path.replace('\\', '/')
                    if f'cache/{category}/' in normalized_path or normalized_path.endswith(f'cache/{category}'):
                        file_name = row_data.get(b'info:file_name', b'').decode('utf-8', errors='ignore')
                        keywords_str = row_data.get(b'data:keywords', b'').decode('utf-8', errors='ignore')
                        high_freq_str = row_data.get(b'data:high_freq_words', b'').decode('utf-8', errors='ignore')
                        
                        all_results.append({
                            'file_name': file_name,
                            'hdfs_path': hdfs_path,
                            'keywords': [k.strip() for k in keywords_str.split(',') if k.strip()],
                            'high_freq_words': [w.strip() for w in high_freq_str.split(',') if w.strip()],
                            'row_key': row_key.decode('utf-8', errors='ignore')
                        })
                except Exception:
                    continue
            
            # 计算分页信息
            total = len(all_results)
            pages = (total + per_page - 1) // per_page if total > 0 else 0  # 向上取整
            
            # 确保页码有效
            page = max(1, min(page, pages)) if pages > 0 else 1
            
            # 计算分页切片
            start = (page - 1) * per_page
            end = start + per_page
            paginated_results = all_results[start:end]
            
            return {
                'results': paginated_results,
                'total': total,
                'page': page,
                'per_page': per_page,
                'pages': pages
            }
    
    except Exception as e:
        print(f"获取分类文档错误: {e}")
        return {
            'results': [],
            'total': 0,
            'page': page,
            'per_page': per_page,
            'pages': 0
        }

