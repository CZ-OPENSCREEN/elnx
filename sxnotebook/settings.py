from django.conf import settings

settings.NOTEBOOK_RECORD_LOCK_DURATION = getattr(
    settings, "NOTEBOOK_RECORD_LOCK_DURATION", 30*60
)
