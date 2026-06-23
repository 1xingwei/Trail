"""RAG 文档管理接口"""
import os
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from ..db import get_db
from ..db import crud
from ..core.config import UPLOAD_DIR
from ..core.llm import get_embeddings
from ..rag.loader import load_document
from ..rag.splitter import split_documents
from ..rag.vector_store import get_vector_store, reset_vector_store
from ..models.schemas import RAGDocumentListResponse

router = APIRouter()


@router.post("/api/rag/documents")
async def upload_rag_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """上传文档到 RAG 知识库"""
    if not file.filename:
        raise HTTPException(status_code=400, detail="文件名不能为空")

    # 保存文件
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in (".txt", ".pdf", ".docx", ".csv"):
        raise HTTPException(status_code=400, detail=f"不支持的文件类型: {ext}")

    file_path = os.path.join(UPLOAD_DIR, "documents", file.filename)
    content = await file.read()
    with open(file_path, "wb") as f:
        f.write(content)

    # 加载并分块
    try:
        docs = load_document(file_path)
        chunks = split_documents(docs)

        # 为每个 chunk 添加元数据
        for i, chunk in enumerate(chunks):
            chunk.metadata["source"] = file.filename
            chunk.metadata["chunk_index"] = i

        # 存入向量存储
        vs = get_vector_store(get_embeddings())
        vs.add_documents(chunks)

        # 读取完整文本用于数据库记录
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            full_text = f.read()

        doc = await crud.create_rag_document(
            db, file.filename, full_text[:10000], len(chunks)
        )

        return {
            "document": {
                "id": doc.id,
                "filename": doc.filename,
                "chunk_count": doc.chunk_count,
                "created_at": doc.created_at,
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文档处理失败: {str(e)}")


@router.get("/api/rag/documents", response_model=RAGDocumentListResponse)
async def list_rag_documents(db: AsyncSession = Depends(get_db)):
    docs = await crud.list_rag_documents(db)
    return RAGDocumentListResponse(
        documents=[
            {
                "id": d.id,
                "filename": d.filename,
                "chunk_count": d.chunk_count,
                "created_at": d.created_at,
            }
            for d in docs
        ]
    )


@router.delete("/api/rag/documents/{doc_id}")
async def delete_rag_document(doc_id: str, db: AsyncSession = Depends(get_db)):
    ok = await crud.delete_rag_document(db, doc_id)
    if not ok:
        raise HTTPException(status_code=404, detail="文档不存在")
    # 重建向量存储
    reset_vector_store()
    return {"status": "deleted"}
