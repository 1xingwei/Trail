"""核心配置"""
import os

# 从 .env 文件加载（如果存在）
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))
except ImportError:
    pass

# DeepSeek API 配置 — 必须在环境变量中设置
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.deepseek.com/v1")
MODEL = os.getenv("MODEL", "deepseek-chat")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")

if not OPENAI_API_KEY:
    raise RuntimeError(
        "未设置 OPENAI_API_KEY 环境变量。请创建 backend/py/.env 文件并设置: OPENAI_API_KEY=sk-xxx"
    )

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

# JWT 认证 — 生产环境必须设置环境变量
JWT_SECRET = os.getenv("JWT_SECRET")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))

if not JWT_SECRET:
    import secrets
    JWT_SECRET = secrets.token_hex(32)
    print(f"[WARNING] 未设置 JWT_SECRET 环境变量，已生成随机密钥: {JWT_SECRET[:8]}...")
    print("[WARNING] 服务重启后所有用户需重新登录，生产环境请设置 JWT_SECRET 环境变量")
