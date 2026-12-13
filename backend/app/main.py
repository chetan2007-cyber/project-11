import time
import uuid
from collections import defaultdict
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_v1_router
from app.core.config import get_settings
from app.core.database import close_db
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, request_id_ctx
from app.websockets import meeting_stream, notification_stream, recording_stream, voice_stream

settings = get_settings()
configure_logging(debug=settings.DEBUG)


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.validate_production_config()
    yield
    await close_db()


app = FastAPI(
    title="HuddlePilot Backend API",
    description="AI-powered workplace assistant converting team conversations into actionable work.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

# Simple in-memory sliding-window rate limiter (per IP) for single-instance protection;
# in multi-instance deployments, back with Redis or API gateway rate limiting.
_RATE_BUCKETS: dict[str, list[float]] = defaultdict(list)


@app.middleware("http")
async def request_context_and_rate_limit(request: Request, call_next):
    req_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    token = request_id_ctx.set(req_id)

    client_ip = request.client.host if request.client else "unknown"
    now = time.monotonic()
    window = settings.RATE_LIMIT_WINDOW_SECONDS
    limit = settings.RATE_LIMIT_REQUESTS

    bucket = [t for t in _RATE_BUCKETS[client_ip] if now - t < window]
    if len(bucket) >= limit:
        _RATE_BUCKETS[client_ip] = bucket
        request_id_ctx.reset(token)
        return JSONResponse(
            status_code=429,
            content={
                "success": False,
                "message": "Too many requests. Please slow down.",
                "error": {"code": "RATE_LIMIT_EXCEEDED", "details": {"retry_after_seconds": window}},
                "meta": {"request_id": req_id},
            },
        )
    bucket.append(now)
    _RATE_BUCKETS[client_ip] = bucket

    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        return response
    finally:
        request_id_ctx.reset(token)


# CORS registered last so it wraps all responses including error responses
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


register_exception_handlers(app)

# REST API v1
app.include_router(api_v1_router, prefix=settings.API_PREFIX)

# WebSockets
app.include_router(meeting_stream.router)
app.include_router(voice_stream.router)
app.include_router(notification_stream.router)
app.include_router(recording_stream.router)
