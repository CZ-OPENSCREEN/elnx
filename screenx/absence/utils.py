import datetime
from dateutil.relativedelta import relativedelta, weekdays

from django.utils.timezone import get_current_timezone
from django.conf import settings
# from django.core.mail import mail_admins

try:
    import slack_sdk as slack
except ImportError:
    slack = None


def format_time(time):
    return time.strftime('%H:%M')


def format_date(d, tz=None):
    if isinstance(d, datetime.datetime):
        d = d.astimezone(tz)
        return f"{d.strftime('%a')} {d.date()} {format_time(d.time())}"
    else:
        return f"{d.strftime('%a')} {str(d)}"


def date_range(booking, tz=None):
    date_range = ""
    if booking.dbooked_from:
        fr, to = booking.dbooked_from, booking.dbooked_to
    else:
        fr, to = booking.booked_from, booking.booked_to
    if fr == to:
        date_range = format_date(fr, tz)
    else:
        if not booking.whole_day and fr.date() == to.date():
            d = to.astimezone(tz)
            tof = format_time(d.time())
        else:
            tof = format_date(to, tz)
        date_range = f"{format_date(fr, tz)} - {tof}"
    return date_range


def booking_label(booking, tz=None):
    btype = booking.BookingTypes(booking.type)
    ret = [btype.label]
    if booking.label:
        ret.append(booking.label)
    return " ".join(ret)


def this_week_bounds(weeks=1):
    today = datetime.date.today()
    # 'floor' to Monday, if it is Monday, it won't do anything
    sd = today + relativedelta(weekday=weekdays[0](-1))
    ed = sd + datetime.timedelta(weeks=weeks)
    tz = get_current_timezone()
    edt = datetime.datetime.combine(ed, datetime.time(), tzinfo=tz)
    sdt = datetime.datetime.combine(sd, datetime.time(), tzinfo=tz)
    return (
        (sd, ed), (sdt, edt)
    )


def format_notification(booking, action=None, handle_periodic=True, tz=None):
    if action is None:
        return (
            f"{booking.user.fullname} will be {date_range(booking, tz)} on "
            f"{'periodic ' if booking.period is not None and handle_periodic else ''}"
            f"{booking_label(booking, tz)}"
            f"{f': {booking.note}' if booking.note else ''}"
        )
    else:
        return (
            f"{booking.user.fullname} {action} "
            f"his/hers {'periodic ' if booking.period is not None and handle_periodic else ''}"
            f"{booking_label(booking)} on {date_range(booking)}"
            f"{f': {booking.note}' if booking.note else ''}"
        )


def slack_clients(groups):
    res = {}
    if slack:
        token = getattr(settings, "ABSENCE_SLACK_TOKEN", None)
        channel = getattr(settings, "ABSENCE_SLACK_CHANNEL", None)
        tch = {}
        if not token and not channel:
            # tch = []
            for ug in groups:
                t, ch = ug.get_settings("slack_api_token", "absence_slack_channel")
                if t and ch:
                    tch[ug] = (t, ch)
        else:
            tch[groups[0]] = (token, channel)
        for ug, (token, channel) in tch.items():
            if not channel.startswith("#"):
                channel = f"#{channel}"
            # self.slack_channel = channel
            res[ug] = (slack.WebClient(token=token), channel)
    return res
