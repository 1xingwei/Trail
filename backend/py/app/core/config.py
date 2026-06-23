"""核心配置"""
import os

# DeepSeek API 配置
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "sk-050afe06dd58421dab1d3c0312a24caa")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com/v1")
MODEL = os.getenv("MODEL", "deepseek-chat")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

# 数据库
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite+aiosqlite:///./data/trippal.db"
)

# RAG
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "512"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "50"))
TOP_K = int(os.getenv("TOP_K", "5"))

# 文件上传
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data", "uploads")
MAX_FILE_SIZE = 32 * 1024 * 1024  # 32MB

# 服务端口
SERVER_PORT = int(os.getenv("SERVER_PORT", "9090"))

# JWT 认证
JWT_SECRET = os.getenv("JWT_SECRET", "trippal-jwt-secret-key-change-in-production")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
