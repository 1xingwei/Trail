"""Pydantic 请求/响应模型"""
from pydantic import BaseModel, Field
from typing import Optional


# ========== Conversation ==========

class CreateConversationRequest(BaseModel):
    title: str = "新对话"


class ConversationResponse(BaseModel):
    id: str
    title: str
    created_at: int
    updated_at: int

    class Config:
        from_attributes = True


class ConversationListResponse(BaseModel):
    conversations: list[ConversationResponse]


class ConversationCreateResponse(BaseModel):
    conversation: ConversationResponse


class ConversationUpdateResponse(BaseModel):
    id: str
    title: str
    updated_at: int


# ========== Message ==========

class AttachmentPayload(BaseModel):
    type: str = "file"  # image | file
    name: str
    url: Optional[str] = None
    base64: Optional[str] = None


class SendMessageRequest(BaseModel):
    content: str = ""
    attachments: Optional[list[AttachmentPayload]] = None


class MessageResponse(BaseModel):
    id: str
    role: str
    content: str
    tool_name: Optional[str] = None
    tool_result: Optional[str] = None
    timestamp: int

    class Config:
        from_attributes = True


class MessageListResponse(BaseModel):
    messages: list[MessageResponse]


# ========== File ==========

class FileUploadResponse(BaseModel):
    files: list[dict]


# ========== RAG ==========

class RAGDocumentResponse(BaseModel):
    id: str
    filename: str
    chunk_count: int
    created_at: int

    class Config:
        from_attributes = True


class RAGDocumentListResponse(BaseModel):
    documents: list[RAGDocumentResponse]
