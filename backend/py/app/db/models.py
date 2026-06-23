"""SQLAlchemy 数据模型"""
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, Integer, DateTime, ForeignKey, Float
from sqlalchemy.orm import relationship
from . import Base


def gen_id() -> str:
    return uuid.uuid4().hex[:16]


def now_ts() -> int:
    return int(datetime.now(timezone.utc).timestamp() * 1000)


class UserModel(Base):
    __tablename__ = "user"

    id = Column(String, primary_key=True, default=gen_id)
    username = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    created_at = Column(Integer, default=now_ts)
    last_login = Column(Integer, default=now_ts)

    conversations = relationship("ConversationModel", back_populates="user", cascade="all, delete-orphan")


class ConversationModel(Base):
    __tablename__ = "conversation"

    id = Column(String, primary_key=True, default=gen_id)
    user_id = Column(String, ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    title = Column(String, default="新对话")
    created_at = Column(Integer, default=now_ts)
    updated_at = Column(Integer, default=now_ts, onupdate=now_ts)

    user = relationship("UserModel", back_populates="conversations")
    messages = relationship("MessageModel", back_populates="conversation", cascade="all, delete-orphan",
                            order_by="MessageModel.timestamp")


class MessageModel(Base):
    __tablename__ = "message"

    id = Column(String, primary_key=True, default=gen_id)
    conversation_id = Column(String, ForeignKey("conversation.id", ondelete="CASCADE"), nullable=False)
    role = Column(String, nullable=False)  # user / assistant / tool
    content = Column(Text, default="")
    tool_name = Column(String, nullable=True)
    tool_result = Column(Text, nullable=True)
    timestamp = Column(Integer, default=now_ts)

    conversation = relationship("ConversationModel", back_populates="messages")


class RAGDocumentModel(Base):
    __tablename__ = "rag_document"

    id = Column(String, primary_key=True, default=gen_id)
    filename = Column(String, nullable=False)
    content = Column(Text, default="")
    chunk_count = Column(Integer, default=0)
    created_at = Column(Integer, default=now_ts)


class RAGChunkModel(Base):
    __tablename__ = "rag_chunk"

    id = Column(String, primary_key=True, default=gen_id)
    document_id = Column(String, ForeignKey("rag_document.id", ondelete="CASCADE"), nullable=False)
    chunk_index = Column(Integer, default=0)
    content = Column(Text, default="")
    embedding = Column(Text, nullable=True)  # JSON string for debug
    created_at = Column(Integer, default=now_ts)
