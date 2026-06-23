"""认证依赖注入 — 解析当前用户"""
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from ..db import get_db
from ..db.models import UserModel
from .security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> UserModel | None:
    """
    从 Bearer Token 解析当前用户。
    如果无 Token 或 Token 无效，返回 None（允许未登录访问部分接口）。
    如果 Token 有效但用户不存在，返回 None。
    """
    if not credentials:
        return None
    payload = decode_access_token(credentials.credentials)
    if not payload:
        return None
    user_id = payload.get("sub")
    if not user_id:
        return None
    from sqlalchemy import select
    result = await db.execute(select(UserModel).where(UserModel.id == user_id))
    return result.scalar_one_or_none()


async def require_user(
    user: UserModel | None = Depends(get_current_user),
) -> UserModel:
    """强制要求登录，否则返回 401"""
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="请先登录")
    return user
