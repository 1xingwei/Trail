"""文件上传接口 — 需登录"""
import os
import uuid
import logging
from fastapi import APIRouter, UploadFile, File, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from ..db import get_db
from ..db import crud
from ..db.models import UserModel
from ..auth.deps import require_user
from ..core.config import UPLOAD_DIR
from ..core.llm import get_embeddings
from ..rag.loader import load_document, SUPPORTED_EXTS
from ..rag.splitter import split_documents
from ..rag.vector_store import get_vector_store
from ..models.schemas import FileUploadResponse

logger = logging.getLogger(__name__)
router = APIRouter()

# 确保上传目录存在
os.makedirs(os.path.join(UPLOAD_DIR, "images"), exist_ok=True)
os.makedirs(os.path.join(UPLOAD_DIR, "documents"), exist_ok=True)


async def _index_to_rag(file_path: str, filename: str, db: AsyncSession):
    """将文档文件向量化并存入 RAG 知识库（后台执行，不阻塞上传响应）"""
    try:
        docs = load_document(file_path)
        chunks = split_documents(docs)
        for i, chunk in enumerate(chunks):
            chunk.metadata["source"] = filename
            chunk.metadata["chunk_index"] = i

        vs = get_vector_store(get_embeddings())
        vs.add_documents(chunks)
        await crud.create_rag_document(db, filename, "", len(chunks))
        logger.info(f"[RAG] 已入库: {filename} ({len(chunks)} 个块)")
    except Exception as e:
        logger.error(f"[RAG] 入库失败 {filename}: {e}")


@router.post("/api/files/{file_type}", response_model=FileUploadResponse)
async def upload_files(
    file_type: str,
    files: list[UploadFile] = File(...),
    user: UserModel = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    """上传文件（images 或 documents），documents 类型自动入库 RAG"""
    if file_type not in ("images", "documents"):
        return FileUploadResponse(files=[])

    subdir = file_type
    result_files = []

    for file in files:
        ext = os.path.splitext(file.filename or "file")[1].lower()
        unique_name = f"{uuid.uuid4().hex}{ext}"
        file_path = os.path.join(UPLOAD_DIR, subdir, unique_name)

        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)

        result_files.append({
            "originalName": file.filename,
            "url": f"/uploads/{subdir}/{unique_name}",
        })

        # documents 类型且格式支持 → 自动向量化入库 RAG
        if file_type == "documents" and ext in SUPPORTED_EXTS:
            await _index_to_rag(file_path, file.filename or unique_name, db)

    return FileUploadResponse(files=result_files)
