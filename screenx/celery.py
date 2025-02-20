import os

from celery import Celery
from celery.signals import task_received

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'screenx.settings')

app = Celery('screenx')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()


@task_received.connect
def set_task_received(request, **kwargs):
    request.task.update_state(request.task_id, state="RECEIVED")
