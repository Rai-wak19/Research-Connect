from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "ResearchConnect AI"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Database
    DATABASE_URL: str = "sqlite:///./researchconnect_dev.db"

    # Supabase Auth & Storage
    SUPABASE_URL: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""
    SUPABASE_STORAGE_BUCKET: str = "research-documents"
    SUPABASE_AVATAR_BUCKET: str = "profile-images"

    # Academic Metadata APIs
    OPENALEX_MAILTO: str = ""
    CROSSREF_MAILTO: str = ""
    SEMANTIC_SCHOLAR_API_KEY: str = ""

    # AI LLM Provider
    # Supported: none, openai, gemini, groq, huggingface, openrouter, ollama, openai_compatible
    LLM_PROVIDER: str = "none"
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_BASE_URL: str = ""
    LLM_TIMEOUT_SECONDS: float = 45.0

    # AI Embedding Provider
    # Supported: none, huggingface, openai, gemini, local
    EMBEDDING_PROVIDER: str = "none"
    EMBEDDING_API_KEY: str = ""
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DIM: int = 384
    EMBEDDING_TIMEOUT_SECONDS: float = 30.0

    # Uploads & Rate Limits
    MAX_UPLOAD_SIZE_MB: int = 15
    RATE_LIMIT_PER_MINUTE: int = 60
    LOCAL_UPLOAD_DIR: str = "./uploads"

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        return origins or ["http://localhost:3000"]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def is_postgres(self) -> bool:
        return self.DATABASE_URL.startswith("postgres")

    @property
    def is_supabase_configured(self) -> bool:
        url = (self.SUPABASE_URL or "").strip()
        anon = (self.SUPABASE_ANON_KEY or "").strip()
        return bool(
            url
            and anon
            and "your-project-ref" not in url
            and "your-supabase" not in anon
        )

    @property
    def is_llm_configured(self) -> bool:
        provider = (self.LLM_PROVIDER or "none").lower().strip()
        if provider == "none":
            return False
        if provider == "ollama":
            return bool(self.LLM_BASE_URL or self.LLM_MODEL)
        return bool(self.LLM_API_KEY and "your-" not in self.LLM_API_KEY)

    @property
    def is_embedding_configured(self) -> bool:
        provider = (self.EMBEDDING_PROVIDER or "none").lower().strip()
        if provider == "none":
            return False
        if provider == "local":
            return True
        if provider == "huggingface":
            return bool(self.EMBEDDING_API_KEY and "your-" not in self.EMBEDDING_API_KEY)
        return bool(self.EMBEDDING_API_KEY and "your-" not in self.EMBEDDING_API_KEY)


@lru_cache
def get_settings() -> Settings:
    return Settings()

