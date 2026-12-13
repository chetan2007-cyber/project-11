from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.utils.response import success_response

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Liveness check")
async def health_check() -> dict:
    settings = get_settings()
    return success_response(
        data={"status": "healthy", "service": settings.APP_NAME, "env": settings.APP_ENV},
        message="Service is healthy.",
    )


@router.get("/ready", summary="Readiness check (DB & Redis)")
async def readiness_check(db: AsyncSession = Depends(get_db)) -> dict:
    settings = get_settings()
    db_ok = False
    try:
        await db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    redis_ok = False
    try:
        import redis.asyncio as aioredis
        client = aioredis.from_url(settings.REDIS_URL, socket_connect_timeout=1)
        await client.ping()
        await client.aclose()
        redis_ok = True
    except Exception:
        redis_ok = False

    return success_response(
        data={
            "status": "ready" if db_ok else "degraded",
            "database": "connected" if db_ok else "disconnected",
            "redis": "connected" if redis_ok else "unavailable",
        },
        message="Readiness check completed.",
    )
