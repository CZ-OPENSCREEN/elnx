import os

from celery import Celery, Task
from celery.signals import task_received, before_task_publish, task_failure
from billiard.einfo import ExceptionInfo
from django.core.mail import mail_admins
import logging

logger = logging.getLogger("screenx.celery")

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


@before_task_publish.connect
def set_task_publishing(headers, **kwargs):
    logger.info("Task %s is being published", headers["id"])
    # store result before actually publishing the task to avoid
    # a potential race when worker gets the task before we set the state
    app.backend.store_result(headers["id"], result=None, state='QUEUED')


@before_task_publish.connect
def set_task_published(headers, **kwargs):
    logger.info("Task %s was published", headers["id"])


@task_received.connect
def set_task_received(request, **kwargs):
    logger.info("Task %s is received by worker", request.task_id)
    request.task.update_state(request.task_id, state="RECEIVED")


@task_failure.connect
def send_task_failure_email(
    sender: Task, task_id, exception, args, kwargs, traceback, einfo: ExceptionInfo, **rest
):
    subject = f"Celery task {sender.name} failed: {exception}"
    message = (
        f"Task: {sender.name}, ID {task_id}\nargs: "
        f"{args}\nkwargs: {kwargs}\nerror: {exception}\n\n{einfo.traceback}"
    )
    try:
        mail_admins(subject, message)
    except Exception:
        logger.exception("Failed to send task failure email for task %s", task_id)
