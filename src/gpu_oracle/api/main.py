"""FastAPI application entrypoint with API key auth, CORS, and rate limiting."""
from typing import Optional

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from gpu_oracle.core.config import get_settings
from gpu_oracle.core.logging import get_logger, setup_logging
from gpu_oracle.api.middleware.api_key import verify_api_key
from gpu_oracle.api.middleware.rate_limit import rate_limit
from gpu_oracle.api.routes.v1 import router as v1_router


logger = get_logger(__name__)


def create_app() -> FastAPI:
    settings = get_settings()

    # Configure logging as early as possible
    setup_logging()

    docs_url: Optional[str]
    redoc_url: Optional[str]
    if settings.enable_docs:
        docs_url = "/docs"
        redoc_url = "/redoc"
    else:
        docs_url = None
        redoc_url = None

    app = FastAPI(
        title="GPU Oracle API",
        version="2.0.0",
        docs_url=docs_url,
        redoc_url=redoc_url,
        default_response_class=None,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Health endpoint (no auth)
    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok"}

    # Example guarded ping (auth + rate limit)
    @app.get("/v1/ping")
    async def ping(
        _api_key: str = Depends(verify_api_key),
        _rl: None = Depends(rate_limit(max_requests=get_settings().rate_limit_per_minute, window=60)),
    ) -> dict:
        return {"pong": True}

    # Versioned routes
    app.include_router(v1_router, prefix="/v1")

    logger.info("GPU Oracle API initialized")
    return app


app = create_app()


def run() -> None:
    """Launch the API using uvicorn (poetry script entrypoint)."""
    import uvicorn

    uvicorn.run(
        "gpu_oracle.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=get_settings().debug,
        log_level=get_settings().log_level.lower(),
    )


