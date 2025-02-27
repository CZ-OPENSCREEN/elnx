from django.apps import AppConfig


class AbsenceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'screenx.absence'

    def ready(self):
        from screenx.views_usergroups import group_settings
        from screenx.views_users import user_notifications
        group_settings.add_setting("slack", "absence_slack_channel", "Absence slack channel", str)
        user_notifications.add_section("booking", "Booking")
        user_notifications.add_setting("booking", "absence_calendar", "Absence calendar")
