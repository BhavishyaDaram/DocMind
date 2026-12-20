from datetime import datetime

from pydantic import BaseModel, ConfigDict


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    size_bytes: int
    page_count: int | None
    chunk_count: int
    status: str
    error_message: str | None
    created_at: datetime


class UploadResult(BaseModel):
    filename: str
    status: str  # ready | duplicate | failed
    document: DocumentOut | None = None
    error_code: str | None = None
    error: str | None = None


class UploadResponse(BaseModel):
    results: list[UploadResult]
