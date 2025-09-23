# from django.apps import AppConfig
from django.conf import settings
# from django.urls import include
from celery.schedules import crontab
from screenx.apps import ScreenxURLsAutohook

from . import settings as s  # noqa


class AbsenceConfig(ScreenxURLsAutohook):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'screenx.absence'
    default = True
    prefix = "booking/absence/"
    # autohook_urls = False

    # def hook_urls(self):
    #     from django_utils.urls import path as ppath
    #     from .views import AbsenceView
    #     self.root_urlconf.append(
    #         ppath(
    #             self.prefix,
    #             include((
    #                 AbsenceView.get_urls(),
    #                 "absence"
    #             ))
    #         )
    #     )

    def ready(self):
        super().ready()
        from screenx.views_usergroups import group_settings
        from screenx.views_users import user_notifications
        from .models import AbsenceChoices
        group_settings.add_setting("slack", "absence_slack_channel", "Absence slack channel", str)
        group_settings.add_setting(
            "slack", "absence_slack_reporting", "Absence reporting", str, default="weekly",
            choices=[
                ("immediate", "Immediately"),
                ("weekly", "Weekly"),
                ("2weeks", "2 weeks"),
            ]
        )
        group_settings.add_section("absence", "Absence")
        choices = [(v, l) for v, l in AbsenceChoices.choices if v != "request"]
        group_settings.add_setting(
            "absence", "absence_types", "Absence types", list,
            default=[v for v, l in choices],
            choices=choices,
        )
        group_settings.add_setting(
            "absence", "absence_request_types", "Absence types on request", list,
            default=["sick-day", "home-office"],
            choices=choices,
        )
        user_notifications.add_section("booking", "Booking")
        user_notifications.add_setting("booking", "absence_calendar", "Absence calendar")

        settings.CELERY_BEAT_SCHEDULE["absence_notifications"] = {
            "task": "screenx.absence.tasks.weekly_absence_notification",
            "schedule": crontab(day_of_week="mon", hour=8, minute=0),
        }
