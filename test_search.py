#!/usr/bin/env python3
"""
测试搜索功能
"""
import sys
import os

# 添加项目根目录到路径
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from app.search import search_documents

def test_search():
    """测试搜索功能"""
    print("=" * 50)
    print("测试搜索功能")
    print("=" * 50)
    
    # 测试搜索"马克思"
    print("\n1. 搜索 '马克思':")
    results = search_documents("马克思", limit=10)
    print(f"找到 {len(results)} 个结果")
    for i, result in enumerate(results[:5], 1):
        print(f"  {i}. {result['file_name']} (分数: {result['score']:.2f})")
        print(f"     路径: {result['hdfs_path']}")
        if result['keywords']:
            print(f"     关键词: {', '.join(result['keywords'][:5])}")
    
    # 测试搜索"marx"（分类名）
    print("\n2. 搜索 'marx' (分类名):")
    results = search_documents("marx", limit=10)
    print(f"找到 {len(results)} 个结果")
    for i, result in enumerate(results[:5], 1):
        print(f"  {i}. {result['file_name']} (分数: {result['score']:.2f})")
        print(f"     路径: {result['hdfs_path']}")
    
    # 测试搜索"申请表"
    print("\n3. 搜索 '申请表':")
    results = search_documents("申请表", limit=10)
    print(f"找到 {len(results)} 个结果")
    for i, result in enumerate(results[:5], 1):
        print(f"  {i}. {result['file_name']} (分数: {result['score']:.2f})")

if __name__ == "__main__":
    test_search()

