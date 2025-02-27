from django.conf import settings

settings.EVENTS_CALENDAR_REMINDER_CHECK_INTERVAL = getattr(
    settings, "EVENT_CALENDAR_REMINDER_CHECK_INTERVAL", 20 * 60
)

settings.EVENTS_CALENDAR_REMINDER_MOCK = getattr(
    settings, "EVENTS_CALENDAR_REMINDER_MOCK", False
)
