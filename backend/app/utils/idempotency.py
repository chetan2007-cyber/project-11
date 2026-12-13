import hashlib
import json
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import IdempotencyRecord
from app.utils.datetime_utils import utc_now
from datetime import timedelta


def compute_request_hash(payload: Any) -> str:
    serialized = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


async def get_idempotent_response(
    db: AsyncSession,
    key: str,
    endpoint: str,
    user_id: Optional[str] = None,
) -> Optional[IdempotencyRecord]:
    stmt = select(IdempotencyRecord).where(
        IdempotencyRecord.idempotency_key == key,
        IdempotencyRecord.endpoint == endpoint,
    )
    if user_id:
        stmt = stmt.where(IdempotencyRecord.user_id == user_id)
    res = await db.execute(stmt)
    return res.scalar_one_or_none()


async def save_idempotent_response(
    db: AsyncSession,
    key: str,
    endpoint: str,
    request_hash: str,
    response_status: int,
    response_body: dict[str, Any],
    user_id: Optional[str] = None,
    ttl_hours: int = 24,
) -> IdempotencyRecord:
    record = IdempotencyRecord(
        idempotency_key=key,
        endpoint=endpoint,
        user_id=user_id,
        request_hash=request_hash,
        response_status=response_status,
        response_body=response_body,
        expires_at=utc_now() + timedelta(hours=ttl_hours),
    )
    db.add(record)
    await db.flush()
    return record
