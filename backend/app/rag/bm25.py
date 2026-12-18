"""BM25 (Okapi) keyword index in pure Python."""
import math
from collections import Counter

from app.rag.text_utils import tokenize
from app.rag.types import Chunk, RetrievedChunk


class BM25Index:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self._chunks = chunks
        self._tf: list[Counter] = [Counter(tokenize(c.text)) for c in chunks]
        self._len = [sum(tf.values()) for tf in self._tf]
        n = len(chunks)
        self._avg_len = (sum(self._len) / n) if n else 0.0
        df: Counter = Counter()
        for tf in self._tf:
            df.update(tf.keys())
        # Non-negative IDF variant: log(1 + (N - n + 0.5) / (n + 0.5))
        self._idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def __len__(self) -> int:
        return len(self._chunks)

    def search(self, query: str, k: int) -> list[RetrievedChunk]:
        terms = set(tokenize(query))
        if not terms or not self._chunks:
            return []
        scored: list[RetrievedChunk] = []
        for chunk, tf, length in zip(self._chunks, self._tf, self._len):
            score = 0.0
            for term in terms:
                f = tf.get(term, 0)
                if not f:
                    continue
                norm = self.k1 * (1 - self.b + self.b * length / (self._avg_len or 1.0))
                score += self._idf[term] * f * (self.k1 + 1) / (f + norm)
            if score > 0:
                scored.append(RetrievedChunk(chunk, score))
        scored.sort(key=lambda r: r.score, reverse=True)
        return scored[:k]
