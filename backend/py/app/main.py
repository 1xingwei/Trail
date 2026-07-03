"""FastAPI 主入口"""
import os
import logging
import traceback
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse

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

# ========== 全局异常处理器 ==========
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """捕获所有未处理的异常，返回 JSON 而不是空 body"""
    logger.error(f"未处理异常 [{request.method} {request.url.path}]: {exc}\n{traceback.format_exc()}")
    return JSONResponse(
        status_code=500,
        content={"detail": "服务器内部错误，请稍后重试"},
    )

@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    """404 也返回 JSON"""
    return JSONResponse(
        status_code=404,
        content={"detail": "接口不存在"},
    )

# CORS 配置
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:5174").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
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
