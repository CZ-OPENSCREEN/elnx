from django.apps import AppConfig
from django.conf import settings
from celery.schedules import crontab

from . import settings as s  # noqa


class AbsenceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'screenx.absence'

    def ready(self):
        from screenx.views_usergroups import group_settings
        from screenx.views_users import user_notifications
        group_settings.add_setting("slack", "absence_slack_channel", "Absence slack channel", str)
        user_notifications.add_section("booking", "Booking")
        user_notifications.add_setting("booking", "absence_calendar", "Absence calendar")

        settings.CELERY_BEAT_SCHEDULE["absence_notifications"] = {
            "task": "screenx.absence.tasks.weekly_absence_notification",
            "schedule": crontab(day_of_week="mon", hour=8, minute=0),
        }
