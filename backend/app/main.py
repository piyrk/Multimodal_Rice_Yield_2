"""FastAPI Application Server for ClimateRice-AI."""

from typing import Dict, Any
import logging
import os
from starlette.responses import JSONResponse
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from backend.app.api.routes import router as api_router
from backend.app.services.model_service import ModelService

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initializes models on startup."""
    logger.info("Initializing ClimateRice-AI Model Services...")
    ModelService.get_instance()
    yield
    logger.info("Shutting down ClimateRice-AI API server...")


app = FastAPI(
    title="ClimateRice-AI API",
    description=(
        "Research & Production REST API for Climate-Aware Multimodal Deep Learning "
        "for Rice Yield Prediction Using Satellite, Weather, and Soil Data."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

# CORS: only the deployed frontend (and local dev) may call this API from a
# browser. The API holds no cookies or sessions, so credentials stay off.
# (Hardened 2026-11-23: previously allow_origins=["*"] with credentials on,
# which reflected ANY origin — verified live with a foreign Origin header.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in os.getenv(
        "CORS_ORIGINS",
        "https://frontend-gilt-chi-35.vercel.app,http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"
    ).split(",") if origin.strip()],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


# Request-size guard: prediction payloads are a few KB. Oversized bodies are
# rejected before they reach the model (a 3 MB body was accepted live).
MAX_BODY_BYTES = 1_000_000


class RequestBodyLimit:
    """Bound the actual body, including requests without Content-Length."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] != "POST":
            return await self.app(scope, receive, send)
        headers = dict(scope.get("headers", []))
        length = headers.get(b"content-length")
        if length is not None:
            try:
                declared = int(length)
                if declared < 0:
                    raise ValueError()
            except ValueError:
                return await JSONResponse({"detail": "Invalid Content-Length"}, 400)(scope, receive, send)
            if declared > MAX_BODY_BYTES:
                return await JSONResponse({"detail": "Request body too large"}, 413)(scope, receive, send)
        chunks, size = [], 0
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body = message.get("body", b"")
            size += len(body)
            if size > MAX_BODY_BYTES:
                return await JSONResponse({"detail": "Request body too large"}, 413)(scope, receive, send)
            chunks.append(body)
            if not message.get("more_body", False):
                break
        payload = b"".join(chunks)
        delivered = False
        async def replay():
            nonlocal delivered
            if not delivered:
                delivered = True
                return {"type": "http.request", "body": payload, "more_body": False}
            return await receive()
        return await self.app(scope, replay, send)

app.add_middleware(RequestBodyLimit)

# Include API Router
app.include_router(api_router)


@app.get("/", tags=["System"])
def root():
    return {
        "title": "ClimateRice-AI Backend API",
        "version": "1.0.0",
        "documentation": "/docs",
        "health": "/api/v1/health",
        "status": "operational",
    }
