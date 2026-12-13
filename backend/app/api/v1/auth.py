from fastapi import APIRouter, Depends, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.auth import (
    AuthUserResponse,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    ResetPasswordRequest,
)
from app.services.auth_service import AuthService
from app.utils.response import success_response

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED, summary="Register a new user")
async def register(
    payload: RegisterRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict:
    service = AuthService(db)
    user, tokens = await service.register(
        payload,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    return success_response(
        data={
            "user": AuthUserResponse.model_validate(user).model_dump(mode="json"),
            "tokens": tokens.model_dump(mode="json"),
        },
        message="User registered successfully.",
    )


@router.post("/login", summary="Authenticate user and issue JWT tokens")
async def login(
    payload: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict:
    service = AuthService(db)
    user, tokens = await service.login(
        payload,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    return success_response(
        data={
            "user": AuthUserResponse.model_validate(user).model_dump(mode="json"),
            "tokens": tokens.model_dump(mode="json"),
        },
        message="Login successful.",
    )


@router.post("/refresh", summary="Rotate refresh token and issue new access token")
async def refresh(
    payload: RefreshRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict:
    service = AuthService(db)
    tokens = await service.refresh(
        payload.refresh_token,
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    return success_response(
        data={"tokens": tokens.model_dump(mode="json")},
        message="Token refreshed successfully.",
    )


@router.post("/logout", summary="Revoke current or all user sessions")
async def logout(
    payload: LogoutRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    service = AuthService(db)
    await service.logout(
        user_id=current_user.id,
        refresh_token=payload.refresh_token,
        revoke_all=payload.revoke_all,
    )
    return success_response(message="Logged out successfully.")


@router.get("/me", summary="Get current authenticated user")
async def auth_me(current_user: User = Depends(get_current_user)) -> dict:
    return success_response(
        data=AuthUserResponse.model_validate(current_user).model_dump(mode="json"),
        message="Authenticated user retrieved.",
    )


@router.post("/forgot-password", summary="Request a password reset token")
async def forgot_password(
    payload: ForgotPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    from app.core.config import get_settings

    token = await AuthService(db).create_password_reset_token(payload.email)
    data = {"email": payload.email}
    # Only include token in response in non-production environments for testing/dev
    if token and get_settings().APP_ENV != "production":
        data["reset_token"] = token
    return success_response(
        data=data,
        message="If an account with that email exists, a password reset instruction has been issued.",
    )


@router.post("/reset-password", summary="Reset password using a signed reset token")
async def reset_password(
    payload: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db),
) -> dict:
    await AuthService(db).reset_password(payload.reset_token, payload.new_password)
    return success_response(message="Password has been reset successfully.")
