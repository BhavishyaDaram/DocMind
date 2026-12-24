import os
from functools import lru_cache

from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE_DIR, ".env")

load_dotenv(ENV_PATH)

if os.getenv("GEMINI_API_KEY"):
    os.environ["GOOGLE_API_KEY"] = os.getenv("GEMINI_API_KEY")

if os.getenv("HUGGINGFACEHUB_ACCESS_TOKEN"):
    os.environ["HF_TOKEN"] = os.getenv("HUGGINGFACEHUB_ACCESS_TOKEN")


EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
GEMINI_MODEL = "gemini-3.6-flash"


def check_api_key():
    if not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Add it to your .env file."
        )


# Loaded once per server process, not on every question
@lru_cache(maxsize=1)
def get_embedding_model():
    return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)


def new_store():
    """An empty store that holds only one user's uploads."""
    return InMemoryVectorStore(get_embedding_model())


@lru_cache(maxsize=1)
def get_llm():
    check_api_key()

    return ChatGoogleGenerativeAI(
        model=GEMINI_MODEL,
        temperature=0,
        thinking_level="low"
    )


prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            """You are a helpful AI assistant.

Use ONLY the provided context to answer the question.

If the answer is not present in the context,
say: "I could not find the answer in the document."
"""
        ),
        (
            "human",
            """Context:
{context}

Question:
{question}
"""
        )
    ]
)


text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=150
)


def ingest_pdf(file_path: str, store, source_name: str | None = None):
    loader = PyPDFLoader(file_path)

    pages = loader.load()

    chunks = text_splitter.split_documents(pages)

    display_name = source_name or os.path.basename(file_path)

    for chunk in chunks:
        chunk.metadata["source"] = display_name

    if not chunks:
        return 0

    store.add_documents(chunks)

    return len(chunks)


# Up to this many chunks, send the whole document (better summaries)
FULL_CONTEXT_LIMIT = 30


def to_text(content) -> str:
    if isinstance(content, list):
        return "".join(
            c.get("text", "") if isinstance(c, dict) else str(c)
            for c in content
        )
    return str(content)


def stream_answer(query: str, store):
    """Returns (generator of answer text, retrieved docs)."""
    if not store.store:
        return iter(["Please upload a PDF and click Add first."]), []

    if len(store.store) <= FULL_CONTEXT_LIMIT:
        docs = store.similarity_search(query, k=len(store.store))
        docs.sort(key=lambda d: (d.metadata["source"], d.metadata.get("page", 0)))
    else:
        docs = store.max_marginal_relevance_search(
            query, k=6, fetch_k=20, lambda_mult=0.7
        )

    context = "\n\n".join(doc.page_content for doc in docs)
    final_prompt = prompt.invoke({"context": context, "question": query})
    llm = get_llm()

    return (to_text(c.content) for c in llm.stream(final_prompt)), docs
