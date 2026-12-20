from fastapi import APIRouter, Depends, File, Response, UploadFile

from app.api.deps import get_db, get_pipeline, get_settings
from app.core.config import Settings
from app.core.errors import AppError, BadRequestError
from app.rag.pipeline import RAGPipeline
from app.schemas.document import DocumentOut, UploadResponse, UploadResult
from app.services import document_service

router = APIRouter(prefix="/api/documents", tags=["documents"])


@router.post("", response_model=UploadResponse)
def upload_documents(
    files: list[UploadFile] = File(...),
    db=Depends(get_db),
    pipeline: RAGPipeline = Depends(get_pipeline),
    settings: Settings = Depends(get_settings),
) -> UploadResponse:
    """Upload one or more PDFs. Each file is processed independently so one invalid file does not fail the batch."""
    if len(files) > settings.max_files_per_request:
        raise BadRequestError(f"You can upload up to {settings.max_files_per_request} files at a time.")

    results: list[UploadResult] = []
    for upload in files:
        filename = upload.filename or "unnamed.pdf"
        try:
            document, is_duplicate = document_service.ingest_upload(
                db, pipeline, settings, upload.filename, upload.file
            )
        except AppError as exc:
            results.append(
                UploadResult(filename=filename, status="failed", error_code=exc.code, error=exc.message)
            )
            continue

        status = "duplicate" if is_duplicate else document.status
        results.append(
            UploadResult(
                filename=filename,
                status=status,
                document=DocumentOut.model_validate(document),
                error_code="document_processing_failed" if document.status == "failed" else None,
                error=document.error_message if document.status == "failed" else None,
            )
        )
    return UploadResponse(results=results)


@router.get("", response_model=list[DocumentOut])
def list_documents(db=Depends(get_db)):
    return document_service.list_documents(db)


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(doc_id: str, db=Depends(get_db)):
    return document_service.get_document(db, doc_id)


@router.delete("/{doc_id}", status_code=204)
def delete_document(doc_id: str, db=Depends(get_db), pipeline: RAGPipeline = Depends(get_pipeline)) -> Response:
    document_service.delete_document(db, pipeline, doc_id)
    return Response(status_code=204)
