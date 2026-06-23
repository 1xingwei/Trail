"""CRUD 操作"""
from sqlalchemy import select, delete, update
from sqlalchemy.ext.asyncio import AsyncSession
from .models import ConversationModel, MessageModel, RAGDocumentModel, RAGChunkModel, UserModel, gen_id, now_ts


# ========== User ==========

async def get_user_by_username(db: AsyncSession, username: str) -> UserModel | None:
    result = await db.execute(select(UserModel).where(UserModel.username == username))
    return result.scalar_one_or_none()


async def get_user_by_id(db: AsyncSession, user_id: str) -> UserModel | None:
    result = await db.execute(select(UserModel).where(UserModel.id == user_id))
    return result.scalar_one_or_none()


# ========== Conversation ==========

async def list_conversations(db: AsyncSession, user_id: str):
    result = await db.execute(
        select(ConversationModel)
        .where(ConversationModel.user_id == user_id)
        .order_by(ConversationModel.updated_at.desc())
    )
    return result.scalars().all()


async def create_conversation(db: AsyncSession, user_id: str, title: str = "新对话") -> ConversationModel:
    conv = ConversationModel(id=gen_id(), user_id=user_id, title=title)
    db.add(conv)
    await db.commit()
    await db.refresh(conv)
    return conv


async def get_conversation(db: AsyncSession, conv_id: str) -> ConversationModel | None:
    result = await db.execute(select(ConversationModel).where(ConversationModel.id == conv_id))
    return result.scalar_one_or_none()


async def update_conversation_title(db: AsyncSession, conv_id: str, title: str) -> ConversationModel | None:
    conv = await get_conversation(db, conv_id)
    if conv:
        conv.title = title
        conv.updated_at = now_ts()
        await db.commit()
        await db.refresh(conv)
    return conv


async def delete_conversation(db: AsyncSession, conv_id: str) -> bool:
    conv = await get_conversation(db, conv_id)
    if conv:
        await db.delete(conv)
        await db.commit()
        return True
    return False


# ========== Message ==========

async def list_messages(db: AsyncSession, conv_id: str):
    result = await db.execute(
        select(MessageModel)
        .where(MessageModel.conversation_id == conv_id)
        .order_by(MessageModel.timestamp.asc())
    )
    return result.scalars().all()


async def create_message(db: AsyncSession, conv_id: str, role: str, content: str = "",
                         tool_name: str = None, tool_result: str = None) -> MessageModel:
    msg = MessageModel(
        id=gen_id(),
        conversation_id=conv_id,
        role=role,
        content=content,
        tool_name=tool_name,
        tool_result=tool_result,
    )
    db.add(msg)
    # 更新对话的 updated_at
    await db.execute(
        update(ConversationModel)
        .where(ConversationModel.id == conv_id)
        .values(updated_at=now_ts())
    )
    await db.commit()
    await db.refresh(msg)
    return msg


async def get_conversation_history(db: AsyncSession, conv_id: str) -> list[dict]:
    """获取对话历史（用于构建 LLM 上下文）"""
    msgs = await list_messages(db, conv_id)
    history = []
    for m in msgs:
        if m.role == "user":
            history.append({"role": "user", "content": m.content})
        elif m.role == "assistant":
            entry = {"role": "assistant", "content": m.content}
            if m.tool_name:
                entry["content"] = f"[工具调用: {m.tool_name}] {m.content}"
            history.append(entry)
        elif m.role == "tool":
            history.append({
                "role": "assistant",
                "content": f"[工具 {m.tool_name} 结果]: {m.tool_result}"
            })
    return history


# ========== RAG ==========

async def create_rag_document(db: AsyncSession, filename: str, content: str, chunk_count: int) -> RAGDocumentModel:
    doc = RAGDocumentModel(id=gen_id(), filename=filename, content=content, chunk_count=chunk_count)
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    return doc


async def list_rag_documents(db: AsyncSession):
    result = await db.execute(select(RAGDocumentModel).order_by(RAGDocumentModel.created_at.desc()))
    return result.scalars().all()


async def delete_rag_document(db: AsyncSession, doc_id: str) -> bool:
    result = await db.execute(select(RAGDocumentModel).where(RAGDocumentModel.id == doc_id))
    doc = result.scalar_one_or_none()
    if doc:
        await db.delete(doc)
        await db.commit()
        return True
    return False
