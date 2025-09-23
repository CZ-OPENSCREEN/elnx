from datetime import timedelta
try:
    import slack_sdk as slack
except ImportError:
    slack = None

from django.utils.timezone import now
# from django.core.mail import send_mail
from django.conf import settings
from screenx.celery import app
from pandas import Timedelta
from screenx.utils_notification import Notify
from sxbooking.utils import booking_link

from .models import Reminder
# from .settings import (
#     EVENTS_CALENDAR_REMINDER_MOCK as MOCK,
#     EVENT_CALENDAR_REMINDER_CHECK_INTERVAL as RCHECK,
# )


def notify_group(group, message, files=None, notif=None):
    token, channel = group.get_settings(
        "slack_api_token",
        "event_calendar_slack_channel"
    )
    if getattr(settings, "NOTIFICATIONS_FORCE_EMAIL", False):
        print(f"Group Slack notification: {message}")
        return
    if token and channel:
        client = slack.WebClient(token=token)
        uf = []
        for f in files or []:
            title, link = notif.slack_upload(client, f)
            uf.append(f"<{link}|{title}>")

        if uf:
            message = "{}\n{}".format(
                message, "\n".join(uf)
            )

        client.chat_postMessage(
            channel=channel,
            text=message
        )


@app.task(ignore_results=True)
def check_reminders():
    for r in Reminder.objects.filter(
        time__lte=now() + timedelta(
            seconds=settings.EVENTS_CALENDAR_REMINDER_CHECK_INTERVAL
        ),
        event__rejected=False,
        task__isnull=True,
    ):
        ares = fire_reminder.apply_async((r.id, ), eta=r.time)
        r.task = ares.id
        r.save()


@app.task(ignore_results=True)
def fire_reminder(rid):
    from .views import EventActions
    try:
        reminder = Reminder.objects.select_related("event").get(pk=rid)
    except Reminder.DoesNotExist:
        return
    event = reminder.event
    if event.rejected:
        return
    users = set()
    groups = event.groups.all()
    _users = list(event.users.all())  # just explicitely set users
    if reminder.user is None:
        users.add(event.user)
        users.update(_users)
    else:
        users.add(reminder.user)
    if(  # purely group event
        not _users
        and groups
        and event.user.user_groups.filter(pk__in=[g.pk for g in groups]).count()
    ):
        users = []

    # emails = [u.email for u in users if u.email]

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

    event_url = booking_link(
        None,
        event.booked_from or event.dbooked_from,
        EventActions.url_name, EventActions.url_namespace,
        event.pk
    )

    slack_url = f": <{event.url}|{event.url}>" if event.url else ""

    msg = {
        "message": f"{event.label} starts {starts}\n{event_url} {event.url}",
        "slack": f"<{event_url}|{event.label} starts {starts}>{slack_url}"
    }
    if users:
        n = Notify(users)
        n.add(True, "event_calendar.reminder", msg)
        n.send(
            mock=settings.EVENTS_CALENDAR_REMINDER_MOCK
        )

    if reminder.user is None:
        for g in groups:
            notify_group(g, msg["slack"])
