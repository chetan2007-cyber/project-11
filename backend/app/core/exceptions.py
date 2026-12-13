from typing import Any, Optional
from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.core.logging import request_id_ctx


class HuddlePilotException(Exception):
    def __init__(
        self,
        message: str,
        code: str = "INTERNAL_ERROR",
        status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR,
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details or {}
        super().__init__(message)


class AuthenticationError(HuddlePilotException):
    def __init__(self, message: str = "Authentication failed.", code: str = "UNAUTHORIZED", details: Optional[dict] = None):
        super().__init__(message=message, code=code, status_code=status.HTTP_401_UNAUTHORIZED, details=details)


class AuthorizationError(HuddlePilotException):
    def __init__(self, message: str = "You do not have permission to perform this action.", code: str = "FORBIDDEN", details: Optional[dict] = None):
        super().__init__(message=message, code=code, status_code=status.HTTP_403_FORBIDDEN, details=details)


class NotFoundError(HuddlePilotException):
    def __init__(self, message: str = "Resource not found.", code: str = "NOT_FOUND", details: Optional[dict] = None):
        super().__init__(message=message, code=code, status_code=status.HTTP_404_NOT_FOUND, details=details)


class ConflictError(HuddlePilotException):
    def __init__(self, message: str = "Resource conflict.", code: str = "CONFLICT", details: Optional[dict] = None):
        super().__init__(message=message, code=code, status_code=status.HTTP_409_CONFLICT, details=details)


class BadRequestError(HuddlePilotException):
    def __init__(self, message: str = "Invalid request.", code: str = "BAD_REQUEST", details: Optional[dict] = None):
        super().__init__(message=message, code=code, status_code=status.HTTP_400_BAD_REQUEST, details=details)


class RateLimitError(HuddlePilotException):
    def __init__(self, message: str = "Rate limit exceeded.", code: str = "RATE_LIMIT_EXCEEDED", details: Optional[dict] = None):
        super().__init__(message=message, code=code, status_code=status.HTTP_429_TOO_MANY_REQUESTS, details=details)


class ProviderUnavailableError(HuddlePilotException):
    def __init__(self, message: str = "External provider is temporarily unavailable.", code: str = "SERVICE_UNAVAILABLE", details: Optional[dict] = None):
        super().__init__(message=message, code=code, status_code=status.HTTP_503_SERVICE_UNAVAILABLE, details=details)


def _error_payload(message: str, code: str, details: dict[str, Any]) -> dict[str, Any]:
    return {
        "success": False,
        "message": message,
        "error": {
            "code": code,
            "details": details,
        },
        "meta": {
            "request_id": request_id_ctx.get("-"),
        },
    }


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(HuddlePilotException)
    async def huddlepilot_exception_handler(_: Request, exc: HuddlePilotException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(exc.message, exc.code, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content=_error_payload(
                "Request validation failed.",
                "VALIDATION_ERROR",
                {"errors": exc.errors()},
            ),
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        # Never expose stack traces or secret details to clients
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=_error_payload(
                "An unexpected internal error occurred.",
                "INTERNAL_SERVER_ERROR",
                {},
            ),
        )
