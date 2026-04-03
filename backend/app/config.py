"""
Application configuration via pydantic-settings.
All values can be overridden through environment variables or a .env file.
"""
from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    model_config = ConfigDict(env_file=".env", extra="ignore")

    # ---- Database ----
    DATABASE_URL: str = "postgresql+asyncpg://pharma:pharma123@postgres:5432/virtualpharma"

    # ---- Redis / Celery ----
    REDIS_URL: str = "redis://redis:6379/0"

    # ---- JWT Auth ----
    SECRET_KEY: str = "change-in-production-use-secrets-manager"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # ---- MinIO Object Store ----
    MINIO_ENDPOINT: str = "minio:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"

    # ---- ChromaDB Vector Store ----
    CHROMA_HOST: str = "chromadb"
    CHROMA_PORT: int = 8000

    # ---- Environment ----
    ENVIRONMENT: str = "development"  # development / staging / production
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000,https://yourdomain.com"
    REGCHECK_API_URL: str | None = None
    REGCHECK_API_KEY: str | None = None
    PLATFORM_VERSION: str = "VirtualPharma-India v0.5"

    @property
    def cors_origins_list(self) -> list[str]:
        """Return a normalized list of CORS origins from a comma-separated env var."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

settings = Settings()
