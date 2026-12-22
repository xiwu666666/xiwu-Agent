from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent #后端项目的根路径

class Settings(BaseSettings):
    DATABASE_URL: str

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_HOURS: int = 24
    MCP_HOST: str = "127.0.0.1"
    MCP_PORT: int = 8001
    MCP_PATH: str = "/mcp"

    LLM_BASE_URL: str = "https://api.deepseek.com"
    LLM_API_KEY: str = ""
    LLM_MODEL_NAME: str = "deepseek-flash"
    # 14 是本节的演示预算：当前简单图为 6 次“模型→工具”往返及最终回答留出步数。
    # 不是框架默认值；增加中间件或改变执行图后，需要重新验证预算
    AGENT_RECURSION_LIMIT: int = 14

    # 向量模型与对话模型分开配置。
    EMBEDDING_API_KEY: str = ""
    EMBEDDING_BASE_URL: str = "https://api.siliconflow.cn/v1"
    EMBEDDING_MODEL: str = "BAAI/bge-m3"
    CHROMA_COLLECTION: str = "course_docs"
    CHROMA_HOST: str = "127.0.0.1"
    CHROMA_PORT: int = 8002

    # 对话历史按会话 ID 从后端读取，滑动窗口只保留最近 N 轮（每轮=一问一答）。
    HISTORY_MAX_TURNS: int = 8

    # 工具调用超时与重试：只读工具限次重试，写工具只超时不重试。
    TOOL_TIMEOUT_SECONDS: int = 60
    TOOL_RETRY_COUNT: int = 2
    TOOL_READ_ONLY_NAMES: str = "get_my_schedules,search_course_docs"

    # RAG 混合检索：先各取候选，再用倒数排名融合（RRF）重排后取前 N。
    RAG_CANDIDATE_K: int = 10
    RAG_TOP_K: int = 3
    RAG_RRF_K: int = 60

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env", env_file_encoding="utf-8"
    )

settings = Settings()

MAX_FILE_SIZE = 100 * 1024 * 1024
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {
    ".jpg", ".jpeg", ".png", ".gif", ".webp",
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".zip",
}

STUDY_PLAN_MAX_LENGTH = 2000

# 课程资料单独归档，不放进已公开挂载的 uploads 目录。
KB_DIR = BASE_DIR / "data" / "kb"
KB_DIR.mkdir(parents=True, exist_ok=True)


