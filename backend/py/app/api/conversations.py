"""对话管理接口 — 需登录"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from ..db import get_db
from ..db import crud
from ..db.models import UserModel
from ..auth.deps import require_user
from ..models.schemas import (
    CreateConversationRequest,
    ConversationListResponse,
    ConversationCreateResponse,
    ConversationUpdateResponse,
)

router = APIRouter()


@router.get("/api/conversations", response_model=ConversationListResponse)
async def list_conversations(
    user: UserModel = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    conversations = await crud.list_conversations(db, user.id)
    return ConversationListResponse(
        conversations=[
            {
                "id": c.id,
                "title": c.title,
                "created_at": c.created_at,
                "updated_at": c.updated_at,
            }
            for c in conversations
        ]
    )


@router.post("/api/conversations", response_model=ConversationCreateResponse)
async def create_conversation(
    body: CreateConversationRequest,
    user: UserModel = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await crud.create_conversation(db, user.id, body.title)
    return ConversationCreateResponse(
        conversation={
            "id": conv.id,
            "title": conv.title,
            "created_at": conv.created_at,
            "updated_at": conv.updated_at,
        }
    )


@router.delete("/api/conversations/{conv_id}")
async def delete_conversation(
    conv_id: str,
    user: UserModel = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await crud.get_conversation(db, conv_id)
    if not conv or conv.user_id != user.id:
        raise HTTPException(status_code=404, detail="对话不存在")
    await crud.delete_conversation(db, conv_id)
    return {"status": "deleted"}


@router.patch("/api/conversations/{conv_id}", response_model=ConversationUpdateResponse)
async def rename_conversation(
    conv_id: str,
    body: CreateConversationRequest,
    user: UserModel = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await crud.get_conversation(db, conv_id)
    if not conv or conv.user_id != user.id:
        raise HTTPException(status_code=404, detail="对话不存在")
    conv = await crud.update_conversation_title(db, conv_id, body.title)
    return ConversationUpdateResponse(
        id=conv.id,
        title=conv.title,
        updated_at=conv.updated_at,
    )
