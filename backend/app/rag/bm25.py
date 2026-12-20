"""BM25 (Okapi) keyword index in pure Python."""
import math
from collections import Counter

from app.rag.text_utils import tokenize
from app.rag.types import Chunk, RetrievedChunk


class BM25Index:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self._chunks = chunks
        self._term_freqs: list[Counter] = [Counter(tokenize(chunk.text)) for chunk in chunks]
        self._doc_lengths = [sum(tf.values()) for tf in self._term_freqs]
        doc_count = len(chunks)
        self._avg_len = (sum(self._doc_lengths) / doc_count) if doc_count else 0.0

        doc_freqs: Counter = Counter()
        for tf in self._term_freqs:
            doc_freqs.update(tf.keys())
        self._idf = {
            term: math.log(1 + (doc_count - freq + 0.5) / (freq + 0.5))
            for term, freq in doc_freqs.items()
        }

    def __len__(self) -> int:
        return len(self._chunks)

    def search(self, query: str, k: int) -> list[RetrievedChunk]:
        query_terms = set(tokenize(query))
        if not query_terms or not self._chunks:
            return []

        scored: list[RetrievedChunk] = []
        avg_len = self._avg_len or 1.0
        for chunk, term_freq, length in zip(self._chunks, self._term_freqs, self._doc_lengths):
            score = 0.0
            for term in query_terms:
                freq = term_freq.get(term, 0)
                if not freq:
                    continue
                norm = self.k1 * (1 - self.b + self.b * length / avg_len)
                score += self._idf[term] * freq * (self.k1 + 1) / (freq + norm)
            if score > 0:
                scored.append(RetrievedChunk(chunk, score))

        scored.sort(key=lambda item: item.score, reverse=True)
        return scored[:k]
