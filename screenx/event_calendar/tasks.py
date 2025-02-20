from datetime import timedelta

from django.utils.timezone import now
from django.core.mail import send_mail
from django.conf import settings
from screenx.celery import app

from .models import Event, Reminder


@app.task(ignore_results=True)
def check_reminders():
    for r in Reminder.objects.filter(
        time__lte=now() + timedelta(minutes=20),
        task__isnull=True,
    ).select_related("event"):
        users = set()
        if r.user is None:
            users.add(r.event.user)
            for u in r.event.users.all():
                users.add(u)

        else:
            users.add(r.user)
        emails = [u.email for u in users if u.email]
        if emails:
            fire_reminder.apply_async((r.event_id, emails), eta=r.time)


@app.task(ignore_results=True)
def fire_reminder(event_id, emails):
    event = Event.objects.get(pk=event_id)
    d = (event.booked_from or event.dbooked_from) - now()
    print(d)
    # send_mail(f"{event.label} - ScreenX reminder", )
