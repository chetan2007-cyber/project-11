from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import IntegrationProvider
from app.core.exceptions import BadRequestError
from app.models.audit_log import AuditLog
from app.models.user import User
from app.services.integration_service import IntegrationService

ALLOWLISTED_ACTIONS = {
    "SCHEDULE_MEETING",
    "COMPLETE_TASK",
    "ADD_REMINDER",
    "UPDATE_GOOGLE_SHEET_PROGRESS",
    "CREATE_GOOGLE_DOC_REPORT",
}


class ActionRouterService:
    """
    Allowlisted workplace action router.
    Never executes arbitrary AI-generated code, SQL, or shell commands.
    Consequential external actions require confirmation and valid OAuth authorization.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.integration_service = IntegrationService(db)

    async def execute_action(
        self,
        user: User,
        action_name: str,
        params: dict[str, Any],
        confirmed: bool = False,
    ) -> dict[str, Any]:
        if action_name not in ALLOWLISTED_ACTIONS:
            raise BadRequestError(
                f"Action '{action_name}' is not in the allowlisted workplace actions.",
                code="ACTION_NOT_ALLOWLISTED",
            )

        if action_name in ("UPDATE_GOOGLE_SHEET_PROGRESS", "CREATE_GOOGLE_DOC_REPORT"):
            if not confirmed:
                return {
                    "status": "CONFIRMATION_REQUIRED",
                    "action": action_name,
                    "message": f"Please confirm before executing external action '{action_name}'.",
                }
            # Verify user has connected Google OAuth before attempting external Google Docs/Sheets write
            await self.integration_service.get_valid_access_token(user.id, IntegrationProvider.GOOGLE)
            self.db.add(
                AuditLog(
                    user_id=user.id,
                    action=f"ACTION_{action_name}",
                    resource_type="external_action",
                    details={"params": params},
                )
            )
            await self.db.flush()
            return {
                "status": "PROVIDER_ADAPTER_READY",
                "action": action_name,
                "message": "Google OAuth verified. External Docs/Sheets write requires specific document/spreadsheet ID and write scopes.",
            }

        self.db.add(
            AuditLog(
                user_id=user.id,
                action=f"ACTION_{action_name}",
                resource_type="workplace_action",
                details={"params": params},
            )
        )
        await self.db.flush()
        return {"status": "ROUTED", "action": action_name}
