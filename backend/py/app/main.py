"""FastAPI 主入口"""
import os
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .core.config import UPLOAD_DIR, SERVER_PORT
from .api.health import router as health_router
from .api.conversations import router as conversations_router
from .api.messages import router as messages_router
from .api.files import router as files_router
from .api.rag import router as rag_router
from .auth.router import router as auth_router

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期"""
    # 启动时
    os.makedirs("data", exist_ok=True)
    os.makedirs(os.path.join(UPLOAD_DIR, "images"), exist_ok=True)
    os.makedirs(os.path.join(UPLOAD_DIR, "documents"), exist_ok=True)
    try:
        from .db import init_db
        await init_db()
        logger.info("数据库初始化完成")
    except Exception as e:
        logger.warning(f"数据库初始化跳过: {e}")
    logger.info(f"TripPal Python 后端启动成功 — http://localhost:{SERVER_PORT}")
    yield
    logger.info("TripPal 后端已关闭")


app = FastAPI(
    title="TripPal API",
    description="智能旅游助手 Python 后端",
    version="2.0.0",
    lifespan=lifespan,
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth_router)
app.include_router(health_router)
app.include_router(conversations_router)
app.include_router(messages_router)
app.include_router(files_router)
app.include_router(rag_router)

# 静态文件服务（上传的文件）
uploads_path = os.path.abspath(UPLOAD_DIR)
if os.path.exists(uploads_path):
    app.mount("/uploads", StaticFiles(directory=uploads_path), name="uploads")
