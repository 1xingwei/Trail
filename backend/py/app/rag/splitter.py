"""文档分块器"""
from langchain_text_splitters import RecursiveCharacterTextSplitter
from ..core.config import CHUNK_SIZE, CHUNK_OVERLAP

splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=["\n\n", "\n", "。", "！", "？", "，", " ", ""],
)


def split_documents(docs):
    """将文档拆分为块"""
    return splitter.split_documents(docs)
