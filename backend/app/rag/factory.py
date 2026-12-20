"""Build a RAGPipeline from application settings."""
from app.core.config import Settings
from app.rag.embeddings import FakeEmbedder, HuggingFaceEmbedder
from app.rag.generator import FakeLLM, GeminiLLM
from app.rag.pipeline import RAGPipeline
from app.rag.reranker import CrossEncoderReranker, OverlapReranker
from app.rag.retriever import Retriever
from app.rag.vector_store import ChromaVectorStore, InMemoryVectorStore


def build_vector_store(settings: Settings):
    return InMemoryVectorStore() if settings.vector_backend == "memory" else ChromaVectorStore(settings.chroma_dir)


def build_pipeline(settings: Settings, store=None) -> RAGPipeline:
    embedder = FakeEmbedder() if settings.embedding_backend == "fake" else HuggingFaceEmbedder(settings.embedding_model)
    store = store if store is not None else build_vector_store(settings)
    reranker = {
        "cross_encoder": lambda: CrossEncoderReranker(settings.reranker_model),
        "overlap": OverlapReranker,
        "none": lambda: None,
    }[settings.reranker_backend]()
    retriever = Retriever(store, embedder, reranker, settings.candidate_k)
    if settings.llm_backend == "fake":
        llm_factory = FakeLLM
    else:
        def llm_factory():
            return GeminiLLM(settings.gemini_api_key, settings.gemini_model)
    return RAGPipeline(
        retriever, embedder, llm_factory, settings.chunk_size, settings.chunk_overlap,
        settings.retrieval_mode, settings.top_k,
    )
