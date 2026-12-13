from fastapi import APIRouter

from app.api.v1 import (
    auth,
    health,
    integrations,
    meetings,
    notifications,
    planner,
    presenter,
    recording,
    reminders,
    scheduling,
    tasks,
    teams,
    transcripts,
    users,
    voice,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(users.router)
api_v1_router.include_router(teams.router)
api_v1_router.include_router(scheduling.router)
api_v1_router.include_router(meetings.router)
api_v1_router.include_router(recording.router)
api_v1_router.include_router(presenter.router)
api_v1_router.include_router(transcripts.router)
api_v1_router.include_router(tasks.router)
api_v1_router.include_router(planner.router)
api_v1_router.include_router(reminders.router)
api_v1_router.include_router(voice.router)
api_v1_router.include_router(notifications.router)
api_v1_router.include_router(integrations.router)
