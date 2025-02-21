from datetime import timedelta

from django.utils.timezone import now
from django.core.mail import send_mail
from django.conf import settings
from screenx.celery import app
from pandas import Timedelta

from .models import Reminder


@app.task(ignore_results=True)
def check_reminders():
    for r in Reminder.objects.filter(
        time__lte=now() + timedelta(seconds=20),
        task__isnull=True,
    ):
        print("sent")
        ares = fire_reminder.apply_async((r.id, ), eta=r.time)
        r.task = ares.id
        r.save()


@app.task(ignore_results=True)
def fire_reminder(rid):
    try:
        reminder = Reminder.objects.select_related("event").get(pk=rid)
    except Reminder.DoesNotExist:
        return
    event = reminder.event
    users = set()
    if reminder.user is None:
        users.add(event.user)
        for u in event.users.all():
            users.add(u)
    else:
        users.add(reminder.user)
    emails = [u.email for u in users if u.email]

    def plural(num):
        return "s" if num > 1 else ""

    if event.whole_day:
        d = event.dbooked_from - now().date()
        if d.days == 0:
            starts = "today"
        elif d.days == 1:
            starts = "tomorrow"
        else:
            starts = f"in {d.days} days"
    else:
        td = Timedelta(event.booked_from - now()).round("min")
        if td.total_seconds() <= 0:
            starts = "now"
        else:
            sp = []
            days = td.days
            if days:
                sp.append(f"{days} day{plural(days)}")
            hours = td.seconds // 3600
            if hours:
                sp.append(f"{hours} hour{plural(hours)}")
            minutes = (td.seconds // 60) % 60
            if minutes:
                sp.append(f"{minutes} minute{plural(minutes)}")
            starts = f"in {' '.join(sp)}"
    if emails:
        send_mail(
            f"{event.label} - ScreenX reminder",
            f"{event.label} starts {starts}",
            settings.DEFAULT_FROM_EMAIL,
            emails
        )
