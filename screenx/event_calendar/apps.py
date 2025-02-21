from django.apps import AppConfig
from django.conf import settings
from . import settings as s  # noqa


class EventCalendarConfig(AppConfig):
    name = 'screenx.event_calendar'

    def ready(self):
        settings.CELERY_BEAT_SCHEDULE["events_check_reminders"] = {
            "task": "screenx.event_calendar.tasks.check_reminders",
            "schedule": settings.EVENT_CALENDAR_REMINDER_CHECK_INTERVAL,
        }
