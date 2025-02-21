from django.conf import settings

settings.EVENT_CALENDAR_REMINDER_CHECK_INTERVAL = getattr(
    settings, "EVENT_CALENDAR_REMINDER_CHECK_INTERVAL", 20 * 60
)
