from django.apps import AppConfig


class AbsenceConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'screenx.absence'

    def ready(self):
        from screenx.views_usergroups import add_setting
        add_setting("slack", "absence_slack_channel", "Absence slack channel", str)
