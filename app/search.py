"""
搜索模块：从 HBase 中搜索文档
"""
import jieba
from typing import List, Dict
from database.hbase import USTCHBase
from database.const import SEARCH_TOP_K

def search_documents(query: str, limit: int = SEARCH_TOP_K) -> List[Dict]:
    """
    搜索文档
    
    Args:
        query: 搜索关键词
        limit: 返回结果数量限制
    
    Returns:
        搜索结果列表，每个结果包含：
        - file_name: 文件名
        - hdfs_path: HDFS 路径
        - keywords: 关键词列表
        - high_freq_words: 高频词列表
        - score: 匹配分数
    """
    # 使用 jieba 分词
    query_words = set(jieba.cut(query))
    
    results = []
    
    try:
        with USTCHBase() as hbase:
            if not hbase.table:
                return results
            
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
                    score = calculate_score(query_words, keywords, high_freq_words, file_name)
                    
                    if score > 0:
                        results.append({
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
            
            # 按分数排序并返回前 limit 个结果
            results.sort(key=lambda x: x['score'], reverse=True)
            return results[:limit]
    
    except Exception as e:
        # 如果 HBase 连接失败，返回空结果
        print(f"搜索错误: {e}")
        return results


def calculate_score(query_words: set, keywords: List[str], high_freq_words: List[str], file_name: str) -> float:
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
    file_name_lower = file_name.lower()
    for word in query_words:
        if word.lower() in file_name_lower:
            score += 10.0
    
    # 关键词匹配（权重中等）
    keywords_set = set([k.lower() for k in keywords])
    matched_keywords = query_words.intersection(keywords_set)
    score += len(matched_keywords) * 5.0
    
    # 高频词匹配（权重较低）
    high_freq_set = set([w.lower() for w in high_freq_words])
    matched_high_freq = query_words.intersection(high_freq_set)
    score += len(matched_high_freq) * 1.0
    
    return score

