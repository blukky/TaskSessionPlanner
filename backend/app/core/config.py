from functools import lru_cache

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = Field(default="local", alias="APP_ENV")
    app_name: str = Field(default="ai-meetingops-backend", alias="APP_NAME")
    api_prefix: str = Field(default="/api", alias="API_PREFIX")
    cors_allowed_origins: str = Field(
        default="http://localhost:5173,http://0.0.0.0:5173,http://127.0.0.1:5173",
        alias="CORS_ALLOWED_ORIGINS",
    )

    postgres_dsn: str = Field(
        default="postgresql+psycopg://meetingops:meetingops@localhost:5432/meetingops",
        alias="POSTGRES_DSN",
    )
    redis_dsn: str = Field(default="redis://localhost:6379/0", alias="REDIS_DSN")
    mcp_base_url: str = Field(default="http://localhost:8101/mcp", alias="MCP_BASE_URL")
    llm_enabled: bool = Field(default=False, alias="LLM_ENABLED")
    llm_provider: str = Field(default="openai", alias="LLM_PROVIDER")
    llm_model: str = Field(default="gpt-4o-mini", alias="LLM_MODEL")
    llm_api_key: str | None = Field(default=None, alias="LLM_API_KEY")
    xai_api_key: str | None = Field(default=None, alias="XAI_API_KEY")
    llm_base_url: str | None = Field(default=None, alias="LLM_BASE_URL")
    llm_temperature: float = Field(default=0.1, alias="LLM_TEMPERATURE", ge=0.0, le=2.0)
    llm_max_tokens: int = Field(default=2000, alias="LLM_MAX_TOKENS", ge=1, le=32_000)
    llm_timeout_seconds: int = Field(default=60, alias="LLM_TIMEOUT_SECONDS", ge=1, le=600)
    llm_max_retries: int = Field(default=2, alias="LLM_MAX_RETRIES", ge=0, le=10)
    llm_fallback_to_rule_based: bool = Field(default=True, alias="LLM_FALLBACK_TO_RULE_BASED")

    session_transcript_min_length: int = Field(default=100, alias="SESSION_TRANSCRIPT_MIN_LENGTH")
    session_transcript_max_length: int = Field(default=100_000, alias="SESSION_TRANSCRIPT_MAX_LENGTH")

    global_confidence_threshold: float = Field(default=0.85, alias="GLOBAL_CONFIDENCE_THRESHOLD")
    follow_up_confidence_threshold: float = Field(default=0.7, alias="FOLLOW_UP_CONFIDENCE_THRESHOLD")
    top_k_context_chunks: int = Field(default=5, alias="TOP_K_CONTEXT_CHUNKS")

    use_in_memory_stores: bool = Field(default=True, alias="USE_IN_MEMORY_STORES")

    @property
    def cors_allowed_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_allowed_origins.split(",") if origin.strip()]

    @property
    def llm_provider_normalized(self) -> str:
        return self.llm_provider.strip().lower()

    @property
    def llm_effective_api_key(self) -> str | None:
        if self.llm_provider_normalized == "grok":
            return self.llm_api_key or self.xai_api_key
        return self.llm_api_key

    @property
    def llm_effective_base_url(self) -> str | None:
        if self.llm_provider_normalized == "grok" and not self.llm_base_url:
            return "https://api.x.ai/v1"
        return self.llm_base_url


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    load_dotenv()
    return Settings()
