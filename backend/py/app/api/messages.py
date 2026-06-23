"""消息接口 — SSE 流式对话 (langchain 1.3+) — 需登录"""
import json
import asyncio
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from ..db import get_db
from ..db import crud
from ..db.models import UserModel
from ..auth.deps import require_user
from ..models.schemas import SendMessageRequest, MessageListResponse
from ..agent.agent import get_agent

router = APIRouter()


@router.get("/api/conversations/{conv_id}/messages", response_model=MessageListResponse)
async def get_messages(
    conv_id: str,
    user: UserModel = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await crud.get_conversation(db, conv_id)
    if not conv or conv.user_id != user.id:
        raise HTTPException(status_code=404, detail="对话不存在")
    messages = await crud.list_messages(db, conv_id)
    return MessageListResponse(
        messages=[
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "tool_name": m.tool_name,
                "tool_result": m.tool_result,
                "timestamp": m.timestamp,
            }
            for m in messages
        ]
    )


@router.post("/api/conversations/{conv_id}/messages")
async def send_message(
    conv_id: str,
    body: SendMessageRequest,
    user: UserModel = Depends(require_user),
    db: AsyncSession = Depends(get_db),
):
    # 验证对话存在且属于当前用户
    conv = await crud.get_conversation(db, conv_id)
    if not conv or conv.user_id != user.id:
        raise HTTPException(status_code=404, detail="对话不存在")

    # 构建用户消息内容
    user_content = body.content or ""
    if body.attachments:
        for att in body.attachments:
            if att.type == "image" and att.base64:
                user_content += f"\n[图片: {att.name}]"
            elif att.type == "file":
                user_content += f"\n[附件: {att.name}]"

    if not user_content.strip() and not body.attachments:
        raise HTTPException(status_code=400, detail="消息内容不能为空")

    # 保存用户消息
    await crud.create_message(db, conv_id, "user", user_content)

    # 如果是第一次提问（标题为"新对话"），自动设置标题为前15个字符
    if conv.title == "新对话":
        pure_text = body.content.strip() if body.content else ""
        if pure_text:
            new_title = pure_text[:15] + ("..." if len(pure_text) > 15 else "")
            await crud.update_conversation_title(db, conv_id, new_title)

    # 获取对话历史并构建 LangChain 消息列表
    history = await crud.get_conversation_history(db, conv_id)
    langchain_messages = []
    for h in history[:-1]:  # 排除刚保存的当前用户消息
        if h["role"] == "user":
            langchain_messages.append(HumanMessage(content=h["content"]))
        elif h["role"] == "assistant":
            langchain_messages.append(AIMessage(content=h["content"]))

    # 添加当前用户消息
    langchain_messages.append(HumanMessage(content=user_content))

    async def event_stream():
        """SSE 事件流生成器"""
        full_response = ""
        try:
            agent = get_agent()
            async for chunk in agent.astream(
                {"messages": langchain_messages},
                stream_mode="messages",
            ):
                if isinstance(chunk, tuple) and len(chunk) == 2:
                    msg, meta = chunk
                else:
                    msg = chunk
                    meta = {}

                if isinstance(msg, AIMessage) and msg.content:
                    content = msg.content
                    if isinstance(content, str):
                        full_response += content
                        yield f"data: {json.dumps({'type': 'text', 'content': content})}\n\n"
                        await asyncio.sleep(0.01)

                if isinstance(msg, AIMessage) and hasattr(msg, "tool_calls") and msg.tool_calls:
                    for tc in msg.tool_calls:
                        tool_name = tc.get("name", "unknown")
                        yield f"data: {json.dumps({'type': 'tool_call', 'tool': tool_name, 'input': str(tc.get('args', {}))})}\n\n"
                        await asyncio.sleep(0.01)

                if isinstance(msg, ToolMessage):
                    await crud.create_message(
                        db, conv_id, "tool",
                        content=str(msg.content),
                        tool_name=getattr(msg, "name", "unknown"),
                        tool_result=str(msg.content)[:2000]
                    )

            if full_response:
                await crud.create_message(db, conv_id, "assistant", full_response)
            else:
                await crud.create_message(db, conv_id, "assistant", "抱歉，我无法处理这个请求。")

            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        except Exception as e:
            error_msg = str(e)
            if not full_response:
                yield f"data: {json.dumps({'type': 'error', 'error': error_msg})}\n\n"
            yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
