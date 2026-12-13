from celery import Celery
from celery.schedules import crontab

from app.core.config import get_settings

settings = get_settings()

celery_app = Celery(
    "huddlepilot",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.workers.meeting_worker",
        "app.workers.reminder_worker",
        "app.workers.calendar_worker",
        "app.workers.notification_worker",
        "app.workers.briefing_worker",
        "app.workers.weekly_wrap_worker",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_default_retry_delay=30,
    task_routes={
        "app.workers.meeting_worker.*": {"queue": "meetings"},
        "app.workers.calendar_worker.*": {"queue": "integrations"},
        "app.workers.*": {"queue": "default"},
    },
    beat_schedule={
        "check-due-reminders-every-5-mins": {
            "task": "app.workers.reminder_worker.dispatch_due_reminders",
            "schedule": crontab(minute="*/5"),
        },
        "check-morning-briefings-every-15-mins": {
            "task": "app.workers.briefing_worker.run_morning_briefings",
            "schedule": crontab(minute="*/15"),
        },
        "check-pre-logoff-every-15-mins": {
            "task": "app.workers.briefing_worker.run_pre_logoff_warnings",
            "schedule": crontab(minute="*/15"),
        },
        "check-weekly-wrapup-every-30-mins": {
            "task": "app.workers.weekly_wrap_worker.run_weekly_wrapups",
            "schedule": crontab(minute="*/30"),
        },
    },
)
