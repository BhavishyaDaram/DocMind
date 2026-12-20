"""Vector stores: ChromaDB (persistent, production) and in-memory (tests, evaluation)."""
import math
from typing import Protocol

from app.rag.types import Chunk, RetrievedChunk


class VectorStore(Protocol):
    def add(self, chunks: list[Chunk], embeddings: list[list[float]] | None = None) -> None: ...
    def query(
        self, embedding: list[float], k: int, doc_ids: list[str] | None = None
    ) -> list[RetrievedChunk]: ...
    def get_all(self, doc_ids: list[str] | None = None) -> list[Chunk]: ...
    def delete_document(self, doc_id: str) -> None: ...
    def count(self, doc_id: str | None = None) -> int: ...


def _cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(x * x for x in vec_a))
    norm_b = math.sqrt(sum(y * y for y in vec_b))
    return dot / (norm_a * norm_b) if norm_a and norm_b else 0.0


class InMemoryVectorStore:
    """Exact cosine vector store used by tests and in-memory benchmarks."""

    def __init__(self) -> None:
        self._items: dict[str, tuple[Chunk, list[float] | None]] = {}

    def add(self, chunks: list[Chunk], embeddings: list[list[float]] | None = None) -> None:
        for index, chunk in enumerate(chunks):
            vector = embeddings[index] if embeddings else None
            self._items[chunk.id] = (chunk, vector)

    @staticmethod
    def _is_allowed(doc_ids: list[str] | None, doc_id: str) -> bool:
        return doc_ids is None or doc_id in doc_ids

    def query(
        self, embedding: list[float], k: int, doc_ids: list[str] | None = None
    ) -> list[RetrievedChunk]:
        scored = [
            RetrievedChunk(chunk, _cosine_similarity(embedding, vector))
            for chunk, vector in self._items.values()
            if vector is not None and self._is_allowed(doc_ids, chunk.doc_id)
        ]
        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:k]

    def get_all(self, doc_ids: list[str] | None = None) -> list[Chunk]:
        return [chunk for chunk, _ in self._items.values() if self._is_allowed(doc_ids, chunk.doc_id)]

    def delete_document(self, doc_id: str) -> None:
        self._items = {key: value for key, value in self._items.items() if value[0].doc_id != doc_id}

    def count(self, doc_id: str | None = None) -> int:
        return len(self.get_all([doc_id] if doc_id else None))


class ChromaVectorStore:
    """Persistent vector store backed by ChromaDB using cosine distance."""

    _BATCH_SIZE = 500

    def __init__(self, persist_dir: str, collection: str = "docmind") -> None:
        import chromadb

        self._client = chromadb.PersistentClient(path=persist_dir)
        self._collection = self._client.get_or_create_collection(
            name=collection, metadata={"hnsw:space": "cosine"}
        )

    @staticmethod
    def _where_filter(doc_ids: list[str] | None):
        if doc_ids is None:
            return None
        return {"doc_id": doc_ids[0]} if len(doc_ids) == 1 else {"doc_id": {"$in": list(doc_ids)}}

    @staticmethod
    def _to_chunk(chunk_id: str, text: str, metadata: dict) -> Chunk:
        return Chunk(
            id=chunk_id,
            text=text,
            doc_id=metadata["doc_id"],
            source=metadata["source"],
            page_number=int(metadata["page_number"]),
            chunk_index=int(metadata["chunk_index"]),
        )

    def add(self, chunks: list[Chunk], embeddings: list[list[float]] | None = None) -> None:
        if embeddings is None:
            raise ValueError("ChromaVectorStore.add requires embeddings")
        for start in range(0, len(chunks), self._BATCH_SIZE):
            batch = chunks[start : start + self._BATCH_SIZE]
            self._collection.add(
                ids=[chunk.id for chunk in batch],
                embeddings=embeddings[start : start + self._BATCH_SIZE],
                documents=[chunk.text for chunk in batch],
                metadatas=[
                    {
                        "doc_id": chunk.doc_id,
                        "source": chunk.source,
                        "page_number": chunk.page_number,
                        "chunk_index": chunk.chunk_index,
                    }
                    for chunk in batch
                ],
            )

    def query(
        self, embedding: list[float], k: int, doc_ids: list[str] | None = None
    ) -> list[RetrievedChunk]:
        if doc_ids is not None and not doc_ids:
            return []
        result = self._collection.query(
            query_embeddings=[embedding],
            n_results=max(1, k),
            where=self._where_filter(doc_ids),
            include=["documents", "metadatas", "distances"],
        )
        retrieved: list[RetrievedChunk] = []
        for chunk_id, text, metadata, distance in zip(
            result["ids"][0],
            result["documents"][0],
            result["metadatas"][0],
            result["distances"][0],
        ):
            retrieved.append(RetrievedChunk(self._to_chunk(chunk_id, text, metadata), 1.0 - float(distance)))
        return retrieved

    def get_all(self, doc_ids: list[str] | None = None) -> list[Chunk]:
        if doc_ids is not None and not doc_ids:
            return []
        result = self._collection.get(
            where=self._where_filter(doc_ids),
            include=["documents", "metadatas"],
        )
        return [
            self._to_chunk(chunk_id, text, metadata)
            for chunk_id, text, metadata in zip(result["ids"], result["documents"], result["metadatas"])
        ]

    def delete_document(self, doc_id: str) -> None:
        self._collection.delete(where={"doc_id": doc_id})

    def count(self, doc_id: str | None = None) -> int:
        if doc_id is None:
            return self._collection.count()
        return len(self._collection.get(where={"doc_id": doc_id}, include=[])["ids"])
