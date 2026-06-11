# from django.apps import AppConfig

from screenx.apps import ScreenxURLsAutohook


class SxmetadataConfig(ScreenxURLsAutohook):
    default_auto_field = 'django.db.models.AutoField'
    name = 'sxmetadata'
    default = True
    prefix = "metadata/"
