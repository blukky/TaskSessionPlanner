from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = Field(default="local", alias="APP_ENV")
    app_name: str = Field(default="ai-meetingops-backend", alias="APP_NAME")
    api_prefix: str = Field(default="/api", alias="API_PREFIX")

    postgres_dsn: str = Field(
        default="postgresql+psycopg://meetingops:meetingops@localhost:5432/meetingops",
        alias="POSTGRES_DSN",
    )
    redis_dsn: str = Field(default="redis://localhost:6379/0", alias="REDIS_DSN")
    mcp_base_url: str = Field(default="http://localhost:8101/mcp", alias="MCP_BASE_URL")

    session_transcript_min_length: int = Field(default=100, alias="SESSION_TRANSCRIPT_MIN_LENGTH")
    session_transcript_max_length: int = Field(default=100_000, alias="SESSION_TRANSCRIPT_MAX_LENGTH")

    global_confidence_threshold: float = Field(default=0.85, alias="GLOBAL_CONFIDENCE_THRESHOLD")
    follow_up_confidence_threshold: float = Field(default=0.7, alias="FOLLOW_UP_CONFIDENCE_THRESHOLD")
    top_k_context_chunks: int = Field(default=5, alias="TOP_K_CONTEXT_CHUNKS")

    use_in_memory_stores: bool = Field(default=True, alias="USE_IN_MEMORY_STORES")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
