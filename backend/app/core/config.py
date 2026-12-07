import os
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent.parent
ROOT_ENV = BASE_DIR.parent / ".env"
BACKEND_ENV = BASE_DIR / ".env"
ENV_FILE = str(BACKEND_ENV if BACKEND_ENV.exists() else ROOT_ENV)


class Settings(BaseSettings):
    APP_NAME: str = "LegalLens – AI Legal Document Intelligence Platform"
    APP_VERSION: str = "1.0.0"

    SECRET_KEY: str = "legallens-dev-secret-change-in-production-9f8a7b6c5d4e"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'legallens.db').as_posix()}"

    AI_PROVIDER: str = "gemini"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    UPLOAD_DIR: str = str(BASE_DIR / "private_uploads")
    MAX_FILE_SIZE_MB: int = 25

    CORS_ORIGINS: str = "http://localhost:5175,http://127.0.0.1:5175,http://localhost:5173,http://127.0.0.1:5173"
    TESSERACT_CMD: str = ""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def max_file_size_bytes(self) -> int:
        return self.MAX_FILE_SIZE_MB * 1024 * 1024


settings = Settings()
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
