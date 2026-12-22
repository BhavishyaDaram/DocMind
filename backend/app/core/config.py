from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]
STORAGE_DIR = BACKEND_DIR / "storage"


class Settings(BaseSettings):

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "DocMind API"
    environment: str = "production"
    log_level: str = "INFO"

    # Storage
    database_url: str = f"sqlite:///{STORAGE_DIR / 'docmind.db'}"
    chroma_dir: str = str(STORAGE_DIR / "chroma")
    upload_dir: str = str(STORAGE_DIR / "uploads")

    warmup_on_startup: bool = False
    auto_create_tables: bool = True

    # Uploads
    max_upload_mb: int = 25
    max_files_per_request: int = 5

    # CORS
    cors_origins: str = ""

    # Models
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    llm_backend: Literal["gemini", "fake"] = "gemini"

    embedding_backend: Literal["huggingface", "fake"] = "huggingface"
    embedding_model: str = (
        "sentence-transformers/all-MiniLM-L6-v2"
    )

    reranker_backend: Literal[
        "cross_encoder", "overlap", "none"
    ] = "cross_encoder"

    reranker_model: str = (
        "cross-encoder/ms-marco-MiniLM-L-6-v2"
    )

    vector_backend: Literal["chroma", "memory"] = "chroma"

    # RAG
    chunk_size: int = 1000
    chunk_overlap: int = 150

    retrieval_mode: Literal[
        "vector", "bm25", "hybrid", "hybrid_rerank"
    ] = "hybrid_rerank"

    top_k: int = 4
    candidate_k: int = 20

    # Evaluation
    eval_dataset_dir: str = "../evaluation/dataset"

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)

    return Settings()
