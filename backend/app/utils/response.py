from typing import Any, Optional
from app.core.logging import request_id_ctx


def success_response(
    data: Any = None,
    message: str = "Operation successful.",
    meta: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    response_meta = {"request_id": request_id_ctx.get("-")}
    if meta:
        response_meta.update(meta)
    return {
        "success": True,
        "message": message,
        "data": data if data is not None else {},
        "meta": response_meta,
    }
