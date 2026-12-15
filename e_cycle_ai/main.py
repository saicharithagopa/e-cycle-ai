"""Application entry point: FastAPI app + minimal presentation layer."""

from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from starlette.requests import Request

from . import __version__
from .api.routes import router as api_router
from .seed import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("e_cycle_ai")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    logger.info("E-Cycle AI starting up; database initialised")
    yield


app = FastAPI(
    title="E-Cycle AI",
    description="Explainable e-waste circular-economy decision support (Milestone 2 starter).",
    version=__version__,
    lifespan=lifespan,
)
app.include_router(api_router)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log one line per request: method, path, status, duration."""
    started = time.time()
    response = await call_next(request)
    logger.info(
        "%s %s -> %s (%.3fs)",
        request.method,
        request.url.path,
        response.status_code,
        time.time() - started,
    )
    return response


@app.get("/health")
def health():
    """Liveness probe used by CI and deployment platforms."""
    return {"status": "ok", "version": __version__}


from pathlib import Path

_INDEX_HTML = Path(__file__).with_name("index.html").read_text(encoding="utf-8")


@app.get("/", response_class=HTMLResponse)
def index():
    """Minimal server-rendered upload form (presentation layer placeholder)."""
    return _INDEX_HTML
