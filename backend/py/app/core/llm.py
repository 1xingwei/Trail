"""LLM 初始化 — 懒加载"""
from langchain_openai import ChatOpenAI
from .config import OPENAI_API_KEY, OPENAI_BASE_URL, MODEL

_llm = None
_embeddings = None


def get_llm():
    """获取 LLM 实例（懒加载）"""
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(
            base_url=OPENAI_BASE_URL,
            api_key=OPENAI_API_KEY,
            model=MODEL,
            temperature=0.7,
            streaming=True,
            timeout=120,
        )
    return _llm


def get_embeddings():
    """获取本地 Embeddings 实例（懒加载，通过 hf-mirror.com 下载模型）"""
    global _embeddings
    if _embeddings is None:
        import os
        os.environ["HF_ENDPOINT"] = "https://hf-mirror.com"
        from langchain_huggingface import HuggingFaceEmbeddings
        _embeddings = HuggingFaceEmbeddings(
            model_name="BAAI/bge-small-zh-v1.5",
            model_kwargs={"device": "cpu"},
            encode_kwargs={"normalize_embeddings": True},
        )
    return _embeddings
