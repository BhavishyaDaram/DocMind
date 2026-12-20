from functools import lru_cache

from app.core.config import get_settings
from app.database.session import get_db
from app.rag.factory import build_pipeline, build_vector_store
from app.rag.pipeline import RAGPipeline

__all__ = ["get_db", "get_pipeline", "get_settings", "get_vector_store"]


@lru_cache
def get_vector_store():
    """Return the process-wide vector store shared by the pipeline and startup reconciliation."""
    return build_vector_store(get_settings())


@lru_cache
def get_pipeline() -> RAGPipeline:
    """Return the process-wide RAG pipeline instance."""
    return build_pipeline(get_settings(), get_vector_store())
