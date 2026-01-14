import os
from typing import List, Dict, Tuple

from app.search import search_documents, get_document_by_path
from app.vector_search import vector_search


"""
Hybrid Search 模块

目标：
- 在“保持现有关键词检索(search_documents) 和 chunk 向量检索(vector_search) 都不变”的前提下
- 新增一个文档级的 Hybrid Search 层：
  - 并行调用关键词文档检索（search_documents）
  - 并行调用 chunk 向量检索（vector_search），并将 chunk 结果映射回所属文档
  - 对文档级结果做可调权重的融合排序
  - 支持配置模式：只 keyword / 只 vector / hybrid

注意：
- 不引入 reranker，不调用额外的 LLM 做排序
- 不改 RAG prompt，仅改检索阶段的文档候选集与排序
"""


def _normalize_scores(score_map: Dict[str, float]) -> Dict[str, float]:
    """
    将一组文档分数做 min-max 归一化到 [0, 1] 区间。
    如果所有分数相同，则全部置为 1.0。
    """
    if not score_map:
        return {}
    values = list(score_map.values())
    min_v, max_v = min(values), max(values)
    if max_v == min_v:
        return {doc_id: 1.0 for doc_id in score_map}
    return {doc_id: (v - min_v) / (max_v - min_v) for doc_id, v in score_map.items()}


def _aggregate_vector_scores(
    chunk_results: List[Dict],
) -> Dict[str, float]:
    """
    将 chunk 级向量检索结果聚合为文档级分数。
    简单策略：对每个文档取其所有 chunk 中的最大相似度分数。
    """
    doc_score: Dict[str, float] = {}
    for item in chunk_results:
        file_path = item.get("file_path", "")
        score = float(item.get("score", 0.0))
        if not file_path:
            continue
        if file_path not in doc_score:
            doc_score[file_path] = score
        else:
            # 取最大相似度（score 越大越相似）
            if score > doc_score[file_path]:
                doc_score[file_path] = score
    return doc_score


def hybrid_search(
    query: str,
    top_k: int = 10,
    mode: str = None,
) -> List[Dict]:
    """
    文档级 Hybrid Search 入口。

    Args:
        query: 用户查询
        top_k: 返回的文档数量
        mode: 搜索模式：
            - "keyword": 只用关键词检索（等价于 search_documents）
            - "vector": 只用 chunk 向量检索（vector_search + 映射到文档）
            - "hybrid": 关键词 + 向量混合（默认）
            - None: 从环境变量 HYBRID_SEARCH_MODE 中读取（默认 hybrid）

    Returns:
        文档级结果列表，每个元素至少包含：
        - file_name
        - hdfs_path
        - keywords
        - high_freq_words
        - score: 融合后的最终分数（越大越相关）
        - row_key: 可选（如果来自 HBase）
    """
    if not query or not query.strip():
        return []

    query = query.strip()

    if mode is None:
        # 默认使用 keyword，避免在未准备好向量模型/离线环境下阻塞请求
        mode = os.getenv("HYBRID_SEARCH_MODE", "keyword")
    mode = mode.lower()

    # ---------- 只关键词模式：直接走原有 search_documents ----------
    if mode == "keyword":
        search_result = search_documents(query, page=1, per_page=top_k)
        return search_result.get("results", [])

    # ---------- 只向量模式：聚合 chunk -> 文档 ----------
    if mode == "vector":
        try:
            chunk_results = vector_search(query, top_k=top_k * 3)
        except Exception:
            # 向量检索不可用（如离线无法加载模型/索引缺失）→ 直接降级为空
            return []
        vec_doc_scores = _aggregate_vector_scores(chunk_results)
        if not vec_doc_scores:
            return []

        # 归一化向量分数
        vec_norm = _normalize_scores(vec_doc_scores)

        # 从 HBase 获取文档元数据
        docs: List[Dict] = []
        for file_path, score in sorted(vec_norm.items(), key=lambda x: x[1], reverse=True)[:top_k]:
            meta = get_document_by_path(file_path) or {}
            docs.append(
                {
                    "file_name": meta.get("file_name", os.path.basename(file_path)),
                    "hdfs_path": file_path,
                    "keywords": meta.get("keywords", []),
                    "high_freq_words": meta.get("high_freq_words", []),
                    "score": float(score),
                    "row_key": file_path,
                }
            )
        return docs

    # ---------- hybrid 模式：关键词 + 向量混合 ----------
    # 1) 关键词检索（多取一些方便融合）
    kw_top_n = max(top_k * 3, top_k)
    kw_result = search_documents(query, page=1, per_page=kw_top_n)
    kw_docs = kw_result.get("results", [])

    # 2) 向量检索（chunk 级）
    vec_top_n = max(top_k * 3, top_k)
    try:
        chunk_results = vector_search(query, top_k=vec_top_n)
    except Exception:
        # 向量检索不可用（如离线无法加载模型/索引缺失）→ 退化为纯关键词检索
        chunk_results = []

    # 3) 将 chunk 结果聚合到文档级
    vec_doc_scores = _aggregate_vector_scores(chunk_results)

    # 4) 构建文档 ID（使用 file_path / hdfs_path 作为统一 ID）
    kw_doc_scores: Dict[str, float] = {}
    kw_doc_meta: Dict[str, Dict] = {}

    for doc in kw_docs:
        file_path = doc.get("hdfs_path", "")
        if not file_path:
            continue
        kw_doc_scores[file_path] = float(doc.get("score", 0.0))
        kw_doc_meta[file_path] = doc

    # 5) 对两路分数分别做归一化
    kw_norm = _normalize_scores(kw_doc_scores)
    vec_norm = _normalize_scores(vec_doc_scores)

    # 6) 加权融合：final = w_kw * kw_norm + (1 - w_kw) * vec_norm
    try:
        w_kw = float(os.getenv("HYBRID_KEYWORD_WEIGHT", "0.6"))
    except ValueError:
        w_kw = 0.6
    w_kw = max(0.0, min(1.0, w_kw))
    w_vec = 1.0 - w_kw

    all_doc_ids = set(kw_norm.keys()) | set(vec_norm.keys())
    fused_docs: List[Tuple[str, float]] = []
    for doc_id in all_doc_ids:
        s_kw = kw_norm.get(doc_id, 0.0)
        s_vec = vec_norm.get(doc_id, 0.0)
        final_score = w_kw * s_kw + w_vec * s_vec
        fused_docs.append((doc_id, final_score))

    # 7) 排序并取前 top_k
    fused_docs.sort(key=lambda x: x[1], reverse=True)
    top_docs = fused_docs[:top_k]

    results: List[Dict] = []
    for file_path, final_score in top_docs:
        # 优先使用关键词检索中的元数据
        if file_path in kw_doc_meta:
            base = dict(kw_doc_meta[file_path])  # 复制一份，避免修改原对象
            base["score"] = float(final_score)
            results.append(base)
        else:
            # 只在向量检索命中的文档：从 HBase 获取元数据
            meta = get_document_by_path(file_path) or {}
            results.append(
                {
                    "file_name": meta.get("file_name", os.path.basename(file_path)),
                    "hdfs_path": file_path,
                    "keywords": meta.get("keywords", []),
                    "high_freq_words": meta.get("high_freq_words", []),
                    "score": float(final_score),
                    "row_key": file_path,
                }
            )

    return results


