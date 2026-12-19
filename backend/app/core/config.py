"""Application settings, read from environment variables (or a .env file)."""
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "DocMind API"
    environment: str = "development"
    log_level: str = "INFO"

    # Storage
    database_url: str = "sqlite:///./storage/docmind.db"
    chroma_dir: str = "./storage/chroma"
    upload_dir: str = "./storage/uploads"
    warmup_on_startup: bool = False  # load models at boot instead of on the first request
    auto_create_tables: bool = False  # use `alembic upgrade head`; True is for quick local runs/tests

    # Uploads
    max_upload_mb: int = 25
    max_files_per_request: int = 5

    # CORS: comma-separated list of allowed origins
    cors_origins: str = "http://localhost:5173"

    # Models
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.6-flash"
    llm_backend: Literal["gemini", "fake"] = "gemini"
    embedding_backend: Literal["huggingface", "fake"] = "huggingface"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    reranker_backend: Literal["cross_encoder", "overlap", "none"] = "cross_encoder"
    reranker_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    vector_backend: Literal["chroma", "memory"] = "chroma"

    # RAG
    chunk_size: int = 1000
    chunk_overlap: int = 150
    retrieval_mode: Literal["vector", "bm25", "hybrid", "hybrid_rerank"] = "hybrid_rerank"
    top_k: int = 4
    candidate_k: int = 20

    # Evaluation
    eval_dataset_dir: str = "../evaluation/dataset"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
