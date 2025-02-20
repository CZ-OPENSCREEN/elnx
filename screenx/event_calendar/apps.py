from django.apps import AppConfig
from django.conf import settings


class EventCalendarConfig(AppConfig):
    name = 'screenx.event_calendar'

    def ready(self):
        settings.CELERY_BEAT_SCHEDULE["events_check_reminders"] = {
            "task": "screenx.event_calendar.tasks.check_reminders",
            "schedule": 10,
        }
        from screenx.views_usergroups import add_setting
        add_setting("slack", "absence_slack_channel", "Absence slack channel", str)
