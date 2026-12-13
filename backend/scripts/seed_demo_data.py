"""Seed demo data: 10 employees, 1 team, sample tasks."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.constants import UserRole
from app.core.database import AsyncSessionLocal
from app.schemas.auth import RegisterRequest
from app.schemas.team import TeamAddMemberRequest, TeamCreateRequest
from app.services.auth_service import AuthService
from app.services.user_service import UserService


async def main() -> None:
    async with AsyncSessionLocal() as db:
        auth_svc = AuthService(db)
        user_svc = UserService(db)

        lead, _ = await auth_svc.register(
            RegisterRequest(full_name="Lead Rahul", email="rahul@huddlepilot.local", password="Password123!")
        )
        team = await user_svc.create_team(lead, TeamCreateRequest(name="Product Squad", organization_name="Acme Corp"))

        for i in range(1, 10):
            emp, _ = await auth_svc.register(
                RegisterRequest(
                    full_name=f"Employee {i}",
                    email=f"emp{i}@huddlepilot.local",
                    password="Password123!",
                    preferred_language="kn" if i % 2 == 0 else "en",
                )
            )
            await user_svc.add_team_member(
                team.id,
                lead.id,
                TeamAddMemberRequest(user_id=emp.id, role=UserRole.EMPLOYEE),
            )
        await db.commit()
        print(f"Seeded team {team.name} ({team.id}) with 10 members.")


if __name__ == "__main__":
    asyncio.run(main())
