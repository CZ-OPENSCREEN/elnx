# from django.apps import AppConfig
from django.conf import settings
from screenx.apps import ScreenxURLsAutohook
from . import settings as s  # noqa


class EventCalendarConfig(ScreenxURLsAutohook):
    name = 'screenx.event_calendar'
    default = True
    prefix = "booking/events/"

    def ready(self):
        super().ready()
        settings.CELERY_BEAT_SCHEDULE["events_check_reminders"] = {
            "task": "screenx.event_calendar.tasks.check_reminders",
            "schedule": settings.EVENTS_CALENDAR_REMINDER_CHECK_INTERVAL,
        }

        from screenx.views_users import user_notifications
        from screenx.views_usergroups import group_settings

        user_notifications.add_section("booking", "Booking")
        user_notifications.add_setting(
            "booking", "event_calendar.notification", "Event calendar notifications"
        )
        user_notifications.add_setting(
            "booking", "event_calendar.reminder", "Event calendar reminders"
        )

        group_settings.add_setting(
            "slack", "event_calendar_slack_channel", "Event calendar slack channel", str
        )
