"""Tokenisation shared by BM25, the fake embedder and evaluation metrics."""
import re

STOPWORDS = frozenset(
    "a an and are as at be by for from has have how in is it its of on or that the "
    "their this to was were what when which who why with does do did can".split()
)

_TOKEN = re.compile(r"[a-z0-9]+")


def tokenize(text: str, drop_stopwords: bool = True) -> list[str]:
    tokens = _TOKEN.findall(text.lower())
    if drop_stopwords:
        tokens = [t for t in tokens if t not in STOPWORDS]
    return tokens


def normalize_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()
