import uuid
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ConnectionStatus, IntegrationProvider
from app.core.exceptions import NotFoundError
from app.core.security import (
    create_oauth_state,
    decrypt_secret,
    encrypt_secret,
    verify_oauth_state,
)
from app.integrations.google.oauth import (
    GOOGLE_SCOPES,
    build_google_auth_url,
    exchange_google_code,
    refresh_google_token,
)
from app.integrations.microsoft.oauth import (
    MICROSOFT_SCOPES,
    build_microsoft_auth_url,
    exchange_microsoft_code,
    refresh_microsoft_token,
)
from app.models.integration import Integration
from app.utils.datetime_utils import utc_now


class IntegrationService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_user_integrations(self, user_id: uuid.UUID) -> list[Integration]:
        res = await self.db.execute(select(Integration).where(Integration.user_id == user_id))
        return list(res.scalars().all())

    def get_connect_url(self, user_id: uuid.UUID, provider: IntegrationProvider) -> tuple[str, str]:
        state = create_oauth_state(str(user_id), provider.value)
        if provider == IntegrationProvider.GOOGLE:
            return build_google_auth_url(state), state
        return build_microsoft_auth_url(state), state

    async def handle_oauth_callback(
        self,
        provider: IntegrationProvider,
        code: str,
        state: str,
    ) -> Integration:
        payload = verify_oauth_state(state, provider.value)
        user_id = uuid.UUID(payload["sub"])

        if provider == IntegrationProvider.GOOGLE:
            token_data = await exchange_google_code(code)
            scopes = GOOGLE_SCOPES
        else:
            token_data = await exchange_microsoft_code(code)
            scopes = MICROSOFT_SCOPES

        res = await self.db.execute(
            select(Integration).where(
                Integration.user_id == user_id,
                Integration.provider == provider.value,
            )
        )
        integration = res.scalar_one_or_none()
        enc_access = encrypt_secret(token_data["access_token"])
        enc_refresh = encrypt_secret(token_data.get("refresh_token", "")) if token_data.get("refresh_token") else None

        if not integration:
            integration = Integration(
                user_id=user_id,
                provider=provider.value,
                encrypted_access_token=enc_access,
                encrypted_refresh_token=enc_refresh,
                token_expiry=token_data.get("expires_at"),
                scopes=scopes,
                connection_status=ConnectionStatus.CONNECTED.value,
            )
            self.db.add(integration)
        else:
            integration.encrypted_access_token = enc_access
            if enc_refresh:
                integration.encrypted_refresh_token = enc_refresh
            integration.token_expiry = token_data.get("expires_at")
            integration.scopes = scopes
            integration.connection_status = ConnectionStatus.CONNECTED.value

        await self.db.flush()
        return integration

    async def get_valid_access_token(self, user_id: uuid.UUID, provider: IntegrationProvider) -> str:
        res = await self.db.execute(
            select(Integration).where(
                Integration.user_id == user_id,
                Integration.provider == provider.value,
            )
        )
        integration = res.scalar_one_or_none()
        if not integration or integration.connection_status == ConnectionStatus.DISCONNECTED.value:
            raise NotFoundError(f"{provider.value} integration is not connected.", code="INTEGRATION_NOT_CONNECTED")

        now = utc_now()
        if integration.token_expiry and integration.token_expiry <= now + timedelta(minutes=2):
            if not integration.encrypted_refresh_token:
                integration.connection_status = ConnectionStatus.EXPIRED.value
                await self.db.flush()
                raise NotFoundError(f"{provider.value} token expired.", code="TOKEN_EXPIRED")

            refresh_tok = decrypt_secret(integration.encrypted_refresh_token)
            if provider == IntegrationProvider.GOOGLE:
                refreshed = await refresh_google_token(refresh_tok)
            else:
                refreshed = await refresh_microsoft_token(refresh_tok)

            integration.encrypted_access_token = encrypt_secret(refreshed["access_token"])
            if refreshed.get("refresh_token"):
                integration.encrypted_refresh_token = encrypt_secret(refreshed["refresh_token"])
            integration.token_expiry = refreshed.get("expires_at")
            integration.connection_status = ConnectionStatus.CONNECTED.value
            await self.db.flush()
            return refreshed["access_token"]

        return decrypt_secret(integration.encrypted_access_token)

    async def disconnect(self, user_id: uuid.UUID, provider: IntegrationProvider) -> None:
        res = await self.db.execute(
            select(Integration).where(
                Integration.user_id == user_id,
                Integration.provider == provider.value,
            )
        )
        integration = res.scalar_one_or_none()
        if not integration:
            raise NotFoundError("Integration not found.", code="INTEGRATION_NOT_FOUND")
        await self.db.delete(integration)
        await self.db.flush()
