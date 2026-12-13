"""Create an initial ADMIN_HR user and default team."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.database import AsyncSessionLocal
from app.schemas.auth import RegisterRequest
from app.schemas.team import TeamCreateRequest
from app.services.auth_service import AuthService
from app.services.user_service import UserService


async def main() -> None:
    async with AsyncSessionLocal() as db:
        auth_svc = AuthService(db)
        user_svc = UserService(db)
        user, _ = await auth_svc.register(
            RegisterRequest(
                full_name="HuddlePilot Admin",
                email="admin@huddlepilot.local",
                password="AdminPassword123!",
            )
        )
        team = await user_svc.create_team(
            user,
            TeamCreateRequest(name="Core Engineering", organization_name="HuddlePilot"),
        )
        await db.commit()
        print(f"Created admin user={user.email} (id={user.id}) and team={team.name} (id={team.id})")


if __name__ == "__main__":
    asyncio.run(main())
