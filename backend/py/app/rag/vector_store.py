"""向量存储"""
import os
from langchain_chroma import Chroma

PERSIST_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "chroma")

_vector_store: Chroma | None = None


def get_vector_store(embedding_fn) -> Chroma:
    """获取或创建向量存储（懒加载）"""
    global _vector_store
    if _vector_store is None:
        os.makedirs(PERSIST_DIR, exist_ok=True)
        _vector_store = Chroma(
            collection_name="rag_documents",
            embedding_function=embedding_fn,
            persist_directory=PERSIST_DIR,
        )
    return _vector_store


def reset_vector_store():
    """重置向量存储"""
    global _vector_store
    _vector_store = None
