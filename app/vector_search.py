import os
from typing import List, Dict, Tuple

import faiss  # 向量检索引擎
import numpy as np
from sentence_transformers import SentenceTransformer

from database.const import LOCAL_CACHE_DIR
from search_key.generate_keys import (
    extract_text_from_pdf,
    extract_text_from_docx,
    extract_text_from_txt,
)


"""
向量检索模块：
- 文档级：使用现有 HBase + 关键词检索（保持不变）
- Chunk 级：新增 FAISS 向量索引，支持正文 chunk 级别的相似度检索

设计约束：
- 不改动现有 HBase / 关键词搜索逻辑，只额外提供一套并行的向量检索能力
- 每个 chunk 形如： [标题] + [正文片段]
- chunk 元数据包括：file_path, doc_title, chunk_id, offset
"""


# 向量索引与元数据的默认保存路径
VECTOR_INDEX_DIR = os.path.join("vector_index")
FAISS_INDEX_FILE = os.path.join(VECTOR_INDEX_DIR, "chunks.index")
META_FILE = os.path.join(VECTOR_INDEX_DIR, "chunks_meta.npy")


_embedding_model: SentenceTransformer | None = None


def _get_embedding_model() -> SentenceTransformer:
    """
    获取本地 SentenceTransformer 模型（单例），默认使用 BAAI/bge-small-zh-v1.5，
    可通过环境变量 LOCAL_EMBEDDING_MODEL 覆盖。
    """
    global _embedding_model
    if _embedding_model is None:
        model_name = os.getenv("LOCAL_EMBEDDING_MODEL", "BAAI/bge-small-zh-v1.5")
        # 离线优先：默认不允许联网下载模型，避免在无外网/无 DNS 的环境里长时间重试导致请求阻塞。
        # 如确实需要联网下载，可设置环境变量 ALLOW_HF_DOWNLOAD=1。
        allow_download = os.getenv("ALLOW_HF_DOWNLOAD", "").strip() in ("1", "true", "True", "yes", "YES")
        try:
            _embedding_model = SentenceTransformer(
                model_name,
                trust_remote_code=True,
                local_files_only=not allow_download,
            )
        except Exception as e:
            if allow_download:
                raise
            # 离线模式且本地没模型：快速失败，让上层直接回退到 keyword 检索
            raise RuntimeError(
                f"Embedding 模型未在本地就绪（{model_name}），且当前为离线模式。"
                f"如需联网下载，请设置 ALLOW_HF_DOWNLOAD=1。原始错误: {e}"
            )
    return _embedding_model


def _embed_texts(texts: List[str]) -> np.ndarray:
    """
    使用本地 SentenceTransformer 批量生成文本向量，并做 L2 归一化，
    以便配合 FAISS 的内积索引近似余弦相似度。
    """
    model = _get_embedding_model()
    # SentenceTransformer 默认支持 batch 内部处理，这里直接 encode
    embeddings = model.encode(
        texts,
        batch_size=64,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=True,
    )
    # 确保 float32
    return embeddings.astype("float32")


def _extract_full_text(file_path: str) -> str:
    """
    根据扩展名抽取单个文档的全文。
    直接复用 generate_keys 中的解析函数，保持解析逻辑一致。
    """
    file_path_lower = file_path.lower()
    if file_path_lower.endswith(".pdf"):
        return extract_text_from_pdf(file_path)
    if file_path_lower.endswith(".docx"):
        return extract_text_from_docx(file_path)
    if file_path_lower.endswith(".txt"):
        return extract_text_from_txt(file_path)
    return ""


def _chunk_text(
    text: str,
    chunk_size: int = 400,
    overlap: int = 80,
) -> List[Tuple[int, str]]:
    """
    将正文按指定长度切分为若干 chunk，支持中文，按字符数切分。

    返回：(offset, chunk_text) 列表，其中 offset 为 chunk 在原文中的起始字符位置。
    """
    chunks: List[Tuple[int, str]] = []
    if not text:
        return chunks

    length = len(text)
    start = 0
    while start < length:
        end = min(start + chunk_size, length)
        chunk = text[start:end]
        chunks.append((start, chunk))
        if end == length:
            break
        # 下一个窗口从 (end - overlap) 开始，实现重叠
        start = max(0, end - overlap)

    return chunks


def build_faiss_index(
    cache_dir: str = LOCAL_CACHE_DIR,
    index_file: str = FAISS_INDEX_FILE,
    meta_file: str = META_FILE,
    chunk_size: int = 400,
    overlap: int = 80,
) -> None:
    """
    离线构建/重建 FAISS 索引：
    - 遍历 cache_dir 下的所有文档
    - 提取标题（文件名）+ 正文
    - 按 chunk_size/overlap 切分正文
    - 对 [标题] + [正文 chunk] 生成 embedding
    - 使用 FAISS 构建向量索引并持久化到本地
    - 将 chunk 元数据（file_path, doc_title, chunk_id, offset）以 numpy 数组形式保存
    """
    os.makedirs(VECTOR_INDEX_DIR, exist_ok=True)

    texts_for_embedding: List[str] = []
    meta: List[Tuple[str, str, int, int]] = []  # (file_path, doc_title, chunk_id, offset)

    # 遍历 cache 目录，先收集所有 chunk 的文本与元数据
    for root, _, files in os.walk(cache_dir):
        for filename in files:
            # 只处理与 generate_keys 一致的三类文档
            if not filename.lower().endswith((".pdf", ".docx", ".txt")):
                continue

            file_path = os.path.join(root, filename)
            doc_title = filename
            full_text = _extract_full_text(file_path)
            if not full_text.strip():
                continue

            chunks = _chunk_text(full_text, chunk_size=chunk_size, overlap=overlap)
            if not chunks:
                continue

            for chunk_id, (offset, chunk_text) in enumerate(chunks):
                # embedding 输入：标题 + 正文 chunk
                combined = f"标题：{doc_title}\n正文片段：{chunk_text}"
                texts_for_embedding.append(combined)
                meta.append((file_path, doc_title, chunk_id, offset))

    if not texts_for_embedding:
        raise RuntimeError("未从 cache 目录中抽取到任何可用文本，无法构建向量索引。")

    # 使用内积索引（配合归一化向量，相当于余弦相似度）
    # 为了控制内存，按 batch 分批生成向量并立即 add 进索引
    model = _get_embedding_model()
    # 先用一个样本探测维度
    sample_vec = model.encode(
        [texts_for_embedding[0]],
        normalize_embeddings=True,
        convert_to_numpy=True,
    ).astype("float32")
    dim = sample_vec.shape[1]

    index = faiss.IndexFlatIP(dim)

    batch_size = 128
    num_texts = len(texts_for_embedding)
    for start in range(0, num_texts, batch_size):
        end = min(start + batch_size, num_texts)
        batch_texts = texts_for_embedding[start:end]
        batch_embeddings = model.encode(
            batch_texts,
            batch_size=batch_size,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        ).astype("float32")
        index.add(batch_embeddings)

    # 保存索引与元数据
    faiss.write_index(index, index_file)
    # 将字符串元数据保存为 numpy 的 object 数组，方便后续加载
    np.save(meta_file, np.array(meta, dtype=object), allow_pickle=True)


def _load_index_and_meta(
    index_file: str = FAISS_INDEX_FILE,
    meta_file: str = META_FILE,
) -> Tuple[faiss.Index, np.ndarray]:
    """
    从本地加载 FAISS 索引和 metadata。
    """
    if not os.path.exists(index_file) or not os.path.exists(meta_file):
        raise RuntimeError(
            "向量索引或元数据文件不存在，请先运行 build_faiss_index 构建索引。"
        )

    index = faiss.read_index(index_file)
    meta = np.load(meta_file, allow_pickle=True)
    return index, meta


def vector_search(query: str, top_k: int = 5) -> List[Dict]:
    """
    向量检索接口（并行通道）：
    - 保持现有关键词/HBase 检索不变
    - 本接口基于正文 chunk 级向量索引返回相似片段

    返回：
        List[{
            "file_path": str,
            "doc_title": str,
            "chunk_id": int,
            "offset": int,
            "score": float,          # L2 距离的相反数（方便与关键词检索的 score 语义对齐：越大越相似）
        }]
    """
    if not query or not query.strip():
        return []

    index, meta = _load_index_and_meta()

    # 这里 embedding 输入只使用 query 文本本身，同样做归一化以配合内积索引
    model = _get_embedding_model()
    query_vec = model.encode(
        [query.strip()],
        normalize_embeddings=True,
        convert_to_numpy=True,
    ).astype("float32")

    # 在 FAISS 中搜索（内积越大，相似度越高）
    similarities, indices = index.search(query_vec, top_k * 2)
    similarities = similarities[0]
    indices = indices[0]

    results: List[Dict] = []
    seen = set()
    for idx, sim in zip(indices, similarities):
        if idx < 0 or idx >= len(meta):
            continue
        file_path, doc_title, chunk_id, offset = meta[idx]
        key = (str(file_path), int(offset))
        if key in seen:
            continue
        seen.add(key)

        score = float(sim)  # 直接作为相似度分数
        results.append(
            {
                "file_path": str(file_path),
                "doc_title": str(doc_title),
                "chunk_id": int(chunk_id),
                "offset": int(offset),
                "score": score,
            }
        )

        if len(results) >= top_k:
            break

    return results


if __name__ == "__main__":
    """
    简单命令行入口：
    - 用于离线构建/更新 FAISS 索引
    - 不影响现有 HBase/关键词搜索流程
    """
    print("开始构建 FAISS 向量索引（chunk 级）...")
    build_faiss_index()
    print("向量索引构建完成。")


