from typing import Optional

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.config import get_settings
from app.core.constants import IntegrationProvider
from app.core.database import get_db
from app.core.exceptions import AuthenticationError
from app.models.user import User
from app.schemas.integration import IntegrationResponse, OAuthConnectResponse
from app.services.integration_service import IntegrationService
from app.utils.response import success_response

router = APIRouter(tags=["Integrations & Webhooks"])


@router.get("/integrations", summary="List connected integrations for current user")
async def list_integrations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    items = await IntegrationService(db).list_user_integrations(current_user.id)
    return success_response(
        data=[IntegrationResponse.model_validate(i).model_dump(mode="json") for i in items],
        message="Integrations retrieved.",
    )


@router.get("/integrations/google/connect", summary="Get Google OAuth 2.0 authorization URL")
async def connect_google(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    url, state = IntegrationService(db).get_connect_url(current_user.id, IntegrationProvider.GOOGLE)
    return success_response(
        data=OAuthConnectResponse(provider="GOOGLE", authorization_url=url, state=state).model_dump(mode="json"),
        message="Google OAuth URL generated.",
    )


@router.get("/integrations/google/callback", summary="Handle Google OAuth 2.0 callback")
async def google_callback(
    code: str = Query(...),
    state: str = Query(...),
    db: AsyncSession = Depends(get_db),
) -> dict:
    integration = await IntegrationService(db).handle_oauth_callback(IntegrationProvider.GOOGLE, code=code, state=state)
    return success_response(
        data=IntegrationResponse.model_validate(integration).model_dump(mode="json"),
        message="Google integration connected.",
    )


@router.get("/integrations/microsoft/connect", summary="Get Microsoft OAuth 2.0 authorization URL")
async def connect_microsoft(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)) -> dict:
    url, state = IntegrationService(db).get_connect_url(current_user.id, IntegrationProvider.MICROSOFT)
    return success_response(
        data=OAuthConnectResponse(provider="MICROSOFT", authorization_url=url, state=state).model_dump(mode="json"),
        message="Microsoft OAuth URL generated.",
    )


@router.get("/integrations/microsoft/callback", summary="Handle Microsoft OAuth 2.0 callback")
async def microsoft_callback(
    code: str = Query(...),
    state: str = Query(...),
    db: AsyncSession = Depends(get_db),
) -> dict:
    integration = await IntegrationService(db).handle_oauth_callback(IntegrationProvider.MICROSOFT, code=code, state=state)
    return success_response(
        data=IntegrationResponse.model_validate(integration).model_dump(mode="json"),
        message="Microsoft integration connected.",
    )


@router.delete("/integrations/{provider}", summary="Disconnect an integration provider")
async def disconnect_integration(
    provider: IntegrationProvider,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await IntegrationService(db).disconnect(current_user.id, provider)
    return success_response(message=f"{provider.value} integration disconnected.")


# --- Webhooks ---


@router.post("/webhooks/google", summary="Receive Google Calendar push notification webhook")
async def google_webhook(
    request: Request,
    x_goog_channel_id: Optional[str] = Header(default=None),
    x_goog_resource_state: Optional[str] = Header(default=None),
) -> dict:
    return success_response(
        data={"channel_id": x_goog_channel_id, "resource_state": x_goog_resource_state},
        message="Google webhook received.",
    )


@router.post("/webhooks/microsoft", summary="Receive Microsoft Graph change notification webhook")
async def microsoft_webhook(
    request: Request,
    validationToken: Optional[str] = Query(default=None),
) -> Response:
    # Microsoft Graph webhook subscription validation handshake
    if validationToken:
        return Response(content=validationToken, media_type="text/plain", status_code=200)

    settings = get_settings()
    body = await request.json()
    for item in body.get("value", []):
        if item.get("clientState") != settings.MICROSOFT_WEBHOOK_CLIENT_STATE:
            raise AuthenticationError("Invalid Microsoft webhook clientState.", code="INVALID_WEBHOOK_STATE")

    return Response(status_code=202)
