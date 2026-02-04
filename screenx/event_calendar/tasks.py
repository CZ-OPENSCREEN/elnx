from datetime import timedelta
try:
    import slack_sdk as slack
except ImportError:
    slack = None

from django.core.checks import messages
from django.utils.timezone import now
# from django.core.mail import send_mail
from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from screenx.celery import app
from pandas import Timedelta
from screenx.utils_notification import Notify
from sxbooking.utils import booking_link

from .models import Reminder
# from .settings import (
#     EVENTS_CALENDAR_REMINDER_MOCK as MOCK,
#     EVENT_CALENDAR_REMINDER_CHECK_INTERVAL as RCHECK,
# )


def notify_group(group, message, files=None, notif=None, subject="Notification", nfilter=None):
    notified = set()
    token, channel = group.get_settings(
        "slack_api_token",
        "event_calendar_slack_channel"
    )
    # if settings.EVENTS_CALENDAR_REMINDER_MOCK:
    #     print(f"Group Slack notification: {message["message"]}")
    #     return set()
    if token and channel and not settings.EVENTS_CALENDAR_REMINDER_MOCK:
        nkey = (token, channel)
        if nkey in nfilter:
            return set()
        client = slack.WebClient(token=token)
        uf = []
        slack_msg = message.get("slack") or message["message"]
        for f in files or []:
            title, link = notif.slack_upload(client, f)
            uf.append(f"<{link}|{title}>")

        if uf:
            slack_msg = "{}\n{}".format(
                slack_msg, "\n".join(uf)
            )

        client.chat_postMessage(
            channel=channel,
            text=slack_msg
        )
        notified.add(nkey)
    else:
        emails = []
        for email in group.user_set.filter(is_active=True).values_list("email", flat=True):
            if email:
                emails.append(email)
        ema = EmailMultiAlternatives(
            subject,
            message["message"],
            settings.DEFAULT_FROM_EMAIL,
            emails,
        )
        if "email-html" in message:
            ema.attach_alternative(message["email-html"], "text/html")
        for m in message:
            for f in files or []:
                ema.attach(f.filename, f.read(), f.content_type)
                f.seek(0)
        ema.send()
        ema.send()
        notified.update(emails)

    return notified


def notify_groups(groups, message, files=None, notif=None, subject="Notification"):
    notified = set()
    for g in groups:
        n = notify_group(
            g, message, files, notif, subject, nfilter=notified
        )
        notified.update(n)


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
    if (  # purely group event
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
        "slack": f"<{event_url}|{event.label} starts {starts}>{slack_url}",
        "email-html": (
            f"<b>{event.label}</b> starts in <b>{starts}</b> "
            f"<a href='{event_url}'>Go to event</a>"
        ),
    }

    if users:
        n = Notify(users)
        n.add(True, "event_calendar.reminder", msg)
        n.send(
            mock=settings.EVENTS_CALENDAR_REMINDER_MOCK
        )

    if reminder.user is None:
        notify_groups(groups, msg, subject=f"{settings.SITE_TITLE} event notigication",)
        # notified = set()
        # for g in groups:
        #     n = notify_group(
        #         g, msg, subject=f"{settings.SITE_TITLE} event notigication", nfilter=notified
        #     )
        #     notified.update(n)
