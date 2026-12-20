"""Upload validation, ingestion and document lifecycle."""
import logging
import os
import uuid
from hashlib import sha256
from pathlib import Path
from typing import BinaryIO

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import (FileTooLargeError, NotFoundError, UnsupportedFileTypeError)
from app.models import Document
from app.rag.pdf_loader import PdfLoadError
from app.rag.pipeline import RAGPipeline

log = logging.getLogger(__name__)
_READ_BLOCK = 1024 * 1024


def _sanitize_filename(filename: str | None) -> str:
    cleaned = os.path.basename((filename or "").replace("\\", "/")).strip()
    return cleaned[:255]


def _spool_to_disk(stream: BinaryIO, temp_path: Path, max_bytes: int) -> tuple[str, int]:
    """Stream an upload to disk while hashing and enforcing the size limit."""
    digest = sha256()
    total_bytes = 0
    try:
        with open(temp_path, "wb") as handle:
            while block := stream.read(_READ_BLOCK):
                total_bytes += len(block)
                if total_bytes > max_bytes:
                    max_mb = max_bytes // (1024 * 1024)
                    raise FileTooLargeError(f"This file exceeds the {max_mb} MB upload limit.")
                digest.update(block)
                handle.write(block)
    except Exception:
        temp_path.unlink(missing_ok=True)
        raise
    return digest.hexdigest(), total_bytes


def ingest_upload(
    db: Session,
    pipeline: RAGPipeline,
    settings: Settings,
    filename: str | None,
    stream: BinaryIO,
) -> tuple[Document, bool]:
    """Validate, store, and index an uploaded PDF. Returns (document, is_duplicate)."""
    safe_name = _sanitize_filename(filename)
    if not safe_name.lower().endswith(".pdf"):
        raise UnsupportedFileTypeError("Only PDF files (.pdf) are supported.")

    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    temp_path = upload_dir / f".incoming-{uuid.uuid4().hex}"
    content_hash, size_bytes = _spool_to_disk(stream, temp_path, settings.max_upload_bytes)

    try:
        with open(temp_path, "rb") as handle:
            if handle.read(5) != b"%PDF-":
                raise UnsupportedFileTypeError("This file does not appear to be a valid PDF.")

        existing = db.scalar(select(Document).where(Document.content_hash == content_hash))
        if existing is not None:
            if existing.status == "ready":
                return existing, True
            delete_document(db, pipeline, existing.id)

        document = Document(
            filename=safe_name,
            stored_path="",
            content_hash=content_hash,
            size_bytes=size_bytes,
            status="processing",
        )
        db.add(document)
        db.flush()

        final_path = upload_dir / f"{document.id}.pdf"
        os.replace(temp_path, final_path)
        document.stored_path = str(final_path)
        db.commit()
    finally:
        temp_path.unlink(missing_ok=True)

    try:
        stats = pipeline.ingest_pdf(final_path, document.id, safe_name)
        document.status = "ready"
        document.page_count = stats.pages
        document.chunk_count = stats.chunks
        document.error_message = None
    except (PdfLoadError, ValueError) as exc:
        document.status = "failed"
        document.error_message = str(exc)[:500]
        pipeline.delete_document(document.id)
    except Exception:
        log.exception("Ingestion failed for %s", safe_name)
        document.status = "failed"
        document.error_message = "We couldn't index this file due to an internal error. Check the server logs for details."
        pipeline.delete_document(document.id)

    db.commit()
    db.refresh(document)
    return document, False


def list_documents(db: Session) -> list[Document]:
    return list(db.scalars(select(Document).order_by(Document.created_at.desc())))


def get_document(db: Session, doc_id: str) -> Document:
    document = db.get(Document, doc_id)
    if document is None:
        raise NotFoundError(f"Document '{doc_id}' was not found.")
    return document


def delete_document(db: Session, pipeline: RAGPipeline, doc_id: str) -> None:
    document = get_document(db, doc_id)
    pipeline.delete_document(document.id)
    if document.stored_path:
        Path(document.stored_path).unlink(missing_ok=True)
    db.delete(document)
    db.commit()


def reconcile_documents(db: Session, store) -> int:
    """Mark documents as failed when their vector entries are missing from the index."""
    reconciled = 0
    for document in db.scalars(select(Document).where(Document.status == "ready")):
        if store.count(document.id) == 0:
            document.status = "failed"
            document.error_message = (
                "The search index for this document is missing (the server's storage may have been reset). "
                "Remove this entry and upload the PDF again."
            )
            reconciled += 1
    if reconciled:
        db.commit()
    return reconciled
