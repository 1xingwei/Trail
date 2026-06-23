"""启动脚本 — 直接运行 uvicorn"""
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=9090,
        reload=False,
        log_level="info",
    )
