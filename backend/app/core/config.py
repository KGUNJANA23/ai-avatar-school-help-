from functools import lru_cache
import os

from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, field_validator

load_dotenv()


def _split_csv(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


class Settings(BaseModel):
    model_config = ConfigDict(extra="ignore")

    app_name: str = "ai-mini-backend"
    environment: str = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:3000"])
    database_url: str = ""
    database_pool_size: int = 5
    database_max_overflow: int = 10
    database_pool_timeout: int = 30
    database_pool_recycle: int = 1800
    secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    log_level: str = "INFO"
    swagger_title: str = "ai-mini API"
    swagger_description: str = "Production backend foundation for ai-mini."
    swagger_version: str = "1.0.0"
    
    # AI Engine Configuration
    llm_provider: str = "groq"
    groq_api_key: str = ""
    groq_model: str = "llama-3.3-70b-versatile"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-pro"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama2"
    openai_api_key: str = ""
    openai_model: str = "gpt-4"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def normalize_cors_origins(cls, value: object) -> list[str]:
        if value is None:
            return []
        if isinstance(value, str):
            return _split_csv(value)
        if isinstance(value, list):
            return value
        return list(value)

    @field_validator("debug", mode="before")
    @classmethod
    def normalize_debug(cls, value: object) -> bool:
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on"}
        return bool(value)

    @field_validator("access_token_expire_minutes", mode="before")
    @classmethod
    def normalize_access_token_expire_minutes(cls, value: object) -> int:
        if isinstance(value, str):
            return int(value)
        return int(value)

    @field_validator("refresh_token_expire_days", mode="before")
    @classmethod
    def normalize_refresh_token_expire_days(cls, value: object) -> int:
        if isinstance(value, str):
            return int(value)
        return int(value)

    @field_validator("database_pool_size", "database_max_overflow", "database_pool_timeout", "database_pool_recycle", mode="before")
    @classmethod
    def normalize_database_pool_values(cls, value: object) -> int:
        if isinstance(value, str):
            return int(value)
        return int(value)

    @field_validator("log_level", mode="before")
    @classmethod
    def normalize_log_level(cls, value: object) -> str:
        return str(value).upper()


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", "ai-mini-backend"),
        environment=os.getenv("ENVIRONMENT", "development"),
        debug=os.getenv("DEBUG", "false"),
        api_v1_prefix=os.getenv("API_V1_PREFIX", "/api/v1"),
        cors_origins=_split_csv(os.getenv("CORS_ORIGINS", "http://localhost:3000")),
        database_url=os.getenv("DATABASE_URL", ""),
        database_pool_size=os.getenv("DATABASE_POOL_SIZE", "5"),
        database_max_overflow=os.getenv("DATABASE_MAX_OVERFLOW", "10"),
        database_pool_timeout=os.getenv("DATABASE_POOL_TIMEOUT", "30"),
        database_pool_recycle=os.getenv("DATABASE_POOL_RECYCLE", "1800"),
        secret_key=os.getenv("SECRET_KEY", "change-me-in-production"),
        jwt_algorithm=os.getenv("JWT_ALGORITHM", "HS256"),
        access_token_expire_minutes=os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"),
        refresh_token_expire_days=os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"),
        log_level=os.getenv("LOG_LEVEL", "INFO"),
        swagger_title=os.getenv("SWAGGER_TITLE", "ai-mini API"),
        swagger_description=os.getenv(
            "SWAGGER_DESCRIPTION", "Production backend foundation for ai-mini."
        ),
        swagger_version=os.getenv("SWAGGER_VERSION", "1.0.0"),
        # AI Engine Configuration
        llm_provider=os.getenv("LLM_PROVIDER", "groq"),
        groq_api_key=os.getenv("GROQ_API_KEY", ""),
        groq_model=os.getenv(
    "GROQ_MODEL",
    "llama-3.3-70b-versatile"
),
        gemini_api_key=os.getenv("GEMINI_API_KEY", ""),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-pro"),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        ollama_model=os.getenv("OLLAMA_MODEL", "llama2"),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4"),
    )
