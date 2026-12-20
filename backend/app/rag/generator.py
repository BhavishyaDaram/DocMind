"""Prompt construction and language model integrations."""
import re
from typing import Protocol

from app.rag.citations import NO_ANSWER
from app.rag.types import RetrievedChunk

SYSTEM_PROMPT = (
    "You are DocMind, a precise document research assistant. Answer the user's question using ONLY "
    "the numbered document excerpts provided.\n\n"
    "Rules:\n"
    "1. Rely strictly on facts explicitly stated in the excerpts. Do not extrapolate, assume, or use outside knowledge.\n"
    "2. Write a natural, clear, well-structured response. Lead with a direct answer, and use short paragraphs or "
    "bullet points when explaining multi-part details.\n"
    "3. Cite supporting excerpt numbers in square brackets immediately after each claim, for example [1] or [2][3]. "
    "Only cite excerpts you actually used.\n"
    f'4. If the excerpts do not contain enough information to answer the question, reply with exactly: "{NO_ANSWER}" '
    "and include no citations or extra commentary."
)


class LLMError(Exception):
    """Raised when the language model is unconfigured or fails to respond."""


def build_context(retrieved: list[RetrievedChunk]) -> str:
    return "\n\n".join(
        f"[{rank}] ({item.chunk.source}, p.{item.chunk.page_number})\n{item.chunk.text}"
        for rank, item in enumerate(retrieved, start=1)
    )


def build_user_prompt(question: str, retrieved: list[RetrievedChunk]) -> str:
    return f"Excerpts:\n{build_context(retrieved)}\n\nQuestion:\n{question}"


class LLM(Protocol):
    def generate(self, system: str, user: str) -> str: ...


def _content_to_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(
            part.get("text", "") if isinstance(part, dict) else str(part) for part in content
        )
    return str(content)


class GeminiLLM:
    def __init__(self, api_key: str, model: str) -> None:
        if not api_key:
            raise LLMError("GEMINI_API_KEY is not configured. Add it to your .env file to generate answers.")
        from langchain_google_genai import ChatGoogleGenerativeAI

        self._llm = ChatGoogleGenerativeAI(model=model, google_api_key=api_key, temperature=0)

    def generate(self, system: str, user: str) -> str:
        try:
            response = self._llm.invoke([("system", system), ("human", user)])
        except Exception as exc:
            raise LLMError(f"Could not generate an answer right now: {exc}") from exc
        return _content_to_text(response.content)


class FakeLLM:
    """Deterministic extractive stand-in for offline tests."""

    def generate(self, system: str, user: str) -> str:
        match = re.search(r"\[1\] \([^)]*\)\n(.+?)(?:\n\n\[2\]|\n\nQuestion:)", user, re.S)
        if not match:
            return NO_ANSWER
        sentence = match.group(1).strip().split(". ")[0].strip()
        return f"{sentence}. [1]"
