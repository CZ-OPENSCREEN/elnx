from django.conf import settings

settings.ABSENCE_NOTIFICATION_MOCK = getattr(
    settings, "ABSENCE_NOTIFICATION_MOCK", False
)


settings.WEEKLY_NOTIFICATIONS = getattr(
    settings, "WEEKLY_NOTIFICATIONS", ("Monday", 8, 0)
)
