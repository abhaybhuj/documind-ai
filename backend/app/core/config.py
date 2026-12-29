from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "DocuMind AI"
    APP_ENV: str = "development"
    DEBUG: bool = True

    DATA_DIR: Path = Path("./data")
    UPLOAD_DIR: Path = Path("./data/uploads")
    INDEX_DIR: Path = Path("./data/indices")
    SQLITE_DB_PATH: Path = Path("./data/documind.db")

    MAX_FILE_SIZE_MB: int = 25
    MAX_PAGES_PER_PDF: int = 250

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    EMBEDDING_PROVIDER: str = "local_hash_ngram"
    EMBEDDING_MODEL: str = "bge-small-local"
    EMBEDDING_DIM: int = 384
    OPENAI_EMBEDDING_BASE_URL: str = ""
    OPENAI_EMBEDDING_API_KEY: str = ""

    CHUNK_SIZE_CHARS: int = 900
    CHUNK_OVERLAP_CHARS: int = 150
    TOP_K_RETRIEVAL: int = 6
    HYBRID_ALPHA: float = 0.65
    MIN_RELEVANCE_SCORE: float = 0.12

    PATRAM_MODE: str = "demo"
    PATRAM_MODEL_ID: str = "bharatgenai/Patram1.5-7B"
    HF_API_TOKEN: str = ""
    HF_TOKEN: str = ""
    PATRAM_VLLM_BASE_URL: str = "http://localhost:30000/v1"
    PATRAM_VLLM_API_KEY: str = ""
    PATRAM_TIMEOUT_SECONDS: int = 60
    PATRAM_MAX_TOKENS: int = 1024
    PATRAM_CONTEXT_LIMIT_TOKENS: int = 32768
    PATRAM_PROMPT_BUDGET_TOKENS: int = 24000

    @property
    def resolved_hf_token(self) -> str:
        return self.HF_TOKEN or self.HF_API_TOKEN

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    def ensure_directories(self) -> None:
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        self.INDEX_DIR.mkdir(parents=True, exist_ok=True)
        self.SQLITE_DB_PATH.parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
