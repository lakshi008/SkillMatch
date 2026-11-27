"""FastAPI application factory. Run: uvicorn skillmatch_api.main:app"""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from core.config import get_settings
from core.logging import setup_logging
from skillmatch_api.ratelimit import limiter
from skillmatch_api.routers import jobs, match, meta, trends
from skillmatch_api.state import load_state


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    setup_logging()
    app.state.sm = load_state()  # models and indexes load once, at startup
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="SkillMatch API",
        version="0.1.0",
        description="Tech job and skill matching on real public job postings. "
        "Every job links to its original source. Resumes are processed in memory only.",
        lifespan=lifespan,
    )
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]
    app.add_middleware(SlowAPIMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )
    for r in (meta.router, jobs.router, match.router, trends.router):
        app.include_router(r)
    return app


app = create_app()
