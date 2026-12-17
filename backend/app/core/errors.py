"""Application errors. Each maps to an HTTP status and a stable machine-readable code."""


class AppError(Exception):
    status_code = 500
    code = "internal_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFoundError(AppError):
    status_code, code = 404, "not_found"


class BadRequestError(AppError):
    status_code, code = 400, "bad_request"


class UnsupportedFileTypeError(AppError):
    status_code, code = 415, "unsupported_file_type"


class FileTooLargeError(AppError):
    status_code, code = 413, "file_too_large"


class DocumentProcessingError(AppError):
    status_code, code = 422, "document_processing_failed"


class NoDocumentsError(AppError):
    status_code, code = 409, "no_documents"


class ServiceUnavailableError(AppError):
    status_code, code = 503, "service_unavailable"
