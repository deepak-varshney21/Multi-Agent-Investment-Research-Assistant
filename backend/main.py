"""
FastAPI Application Entrypoint — The Research Desk (Phase 4 Production Build).
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from backend.api.routes import agents, analytics, auth, health, llm, research, system, watchlist
from backend.core.config import get_settings
from backend.core.logging import configure_logging
from backend.core.middleware import (
    RequestContextAndSecurityMiddleware,
    SlidingWindowRateLimiterMiddleware,
)
from backend.db.session import dispose_db_engine, init_db_engine, init_db_tables
from backend.services.llm_service import get_llm_service
from backend.services.research_service import get_research_service

settings = get_settings()
configure_logging(settings)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db_engine(settings)
    try:
        await init_db_tables()
        logger.info("Database schema initialized successfully.")
    except Exception as exc:
        logger.error("Database initialization failed on startup: %s", type(exc).__name__)

    llm_service = get_llm_service()
    configured = [p.name for p in llm_service.manager.get_providers() if p.is_configured]
    logger.info(
        "Starting %s v%s (%s). Configured LLM providers: %s",
        settings.APP_NAME,
        settings.APP_VERSION,
        settings.ENVIRONMENT,
        configured,
    )
    yield
    await get_research_service().shutdown_background_tasks()
    await dispose_db_engine()
    logger.info("Gracefully shut down %s.", settings.APP_NAME)


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Production FastAPI backend, PostgreSQL persistence, JWT Auth, "
            "Multi-Agent LangGraph orchestration, and centralized LLM fallback infrastructure."
        ),
        lifespan=lifespan,
    )

    # Centralized Exception Handlers (consistent sanitized JSON envelope)
    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        request_id = getattr(request.state, "request_id", None)
        detail = exc.detail
        if isinstance(detail, dict):
            payload = {**detail, "request_id": request_id}
        else:
            payload = {"error": "http_error", "message": str(detail), "request_id": request_id}
        return JSONResponse(status_code=exc.status_code, content=payload, headers=exc.headers)

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        request_id = getattr(request.state, "request_id", None)
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={
                "error": "validation_error",
                "message": "Invalid request payload or parameters.",
                "details": jsonable_encoder(exc.errors()),
                "request_id": request_id,
            },
        )

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_exception_handler(request: Request, exc: SQLAlchemyError):
        request_id = getattr(request.state, "request_id", None)
        logger.error("Database error [%s]: %s", request_id, type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "error": "database_unavailable",
                "message": "Database operation failed or connection is temporarily unavailable.",
                "request_id": request_id,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        request_id = getattr(request.state, "request_id", None)
        logger.exception("Unhandled server exception [%s]", request_id)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "error": "internal_server_error",
                "message": "An unexpected internal error occurred.",
                "request_id": request_id,
            },
        )

    # Security, Rate Limiting & CORS Middlewares
    app.add_middleware(
        SlidingWindowRateLimiterMiddleware,
        max_requests=settings.RATE_LIMIT_REQUESTS,
        window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS,
    )
    app.add_middleware(RequestContextAndSecurityMiddleware, settings=settings)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Mount API routers
    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.include_router(system.router, prefix="/api")
    app.include_router(llm.router, prefix="/api")
    app.include_router(research.router, prefix="/api")
    app.include_router(agents.router, prefix="/api")
    app.include_router(watchlist.router, prefix="/api")
    app.include_router(analytics.router, prefix="/api")

    return app


app = create_app()
