"""FastAPI application factory."""
import logging
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import documents, evaluation, health, query
from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import setup_logging

log = logging.getLogger("docmind")


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        for path in (settings.upload_dir, settings.chroma_dir):
            os.makedirs(path, exist_ok=True)
        if settings.database_url.startswith("sqlite:///"):
            db_dir = os.path.dirname(os.path.abspath(settings.database_url[len("sqlite:///"):]))
            os.makedirs(db_dir, exist_ok=True)

        if settings.auto_create_tables:
            from app import models  # noqa: F401
            from app.database.base import Base
            from app.database.session import get_engine

            Base.metadata.create_all(get_engine())

        from app.api.deps import get_vector_store
        from app.database.session import get_session_factory
        from app.services.document_service import reconcile_documents

        try:
            with get_session_factory()() as db:
                reconciled = reconcile_documents(db, get_vector_store())
            if reconciled:
                log.warning("Marked %d document(s) as failed because their vector index entries are missing", reconciled)
        except Exception:
            # Startup should remain resilient if migrations have not run yet.
            log.exception("Document reconciliation skipped")

        if settings.warmup_on_startup:
            from app.api.deps import get_pipeline

            get_pipeline()

        log.info("DocMind API started (environment=%s)", settings.environment)
        yield

    app = FastAPI(title=settings.app_name, version="2.0.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def access_log(request: Request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        duration_ms = (time.perf_counter() - started) * 1000
        log.info("%s %s -> %s (%d ms)", request.method, request.url.path, response.status_code, duration_ms)
        return response

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError):
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation(_: Request, exc: RequestValidationError):
        first = exc.errors()[0] if exc.errors() else {}
        field = ".".join(str(part) for part in first.get("loc", []) if part != "body")
        message = f"Invalid request for '{field}': {first.get('msg', 'invalid value')}." if field else "Invalid request."
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "validation_error",
                    "message": message,
                    "details": jsonable_encoder(exc.errors()),
                }
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(_: Request, exc: Exception):
        log.exception("Unhandled error")
        return JSONResponse(
            status_code=500,
            content={"error": {"code": "internal_error", "message": "An unexpected server error occurred. Please try again."}},
        )

    for router in (health.router, documents.router, query.router, evaluation.router):
        app.include_router(router)
    return app


app = create_app()
