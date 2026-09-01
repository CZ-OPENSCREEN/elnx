from collections import defaultdict
import json
import logging
# import ics
import io
import icalendar
import html2text
from dateutil import rrule
from datetime import timedelta
# from bs4 import BeautifulSoup as BS


# from django.core.mail import send_mail
# from django.conf import settings
from django.views import View
from django.db.models import Q
from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.contrib.auth import get_user_model

from django_utils.urls import path
from django_utils.middleware import get_current_user

from sxbooking.forms import BookingFormBase
from sxbooking.views import BookingViewBase, BookingActionsBase, BookingSecurityBase
from screenx.utils_notification import Notify
from screenx.models import UserToGroup

from .forms import EventForm, get_permissions, manage_event_reminders
from .models import Event
from .tasks import notify_groups
from .utils import Text2HTML

logger = logging.getLogger(__name__)

User = get_user_model()


def html_text(html):
    h2t = html2text.HTML2Text()
    ignore = [
        "links", "mailto_links", "anchors", "images", "emphasis", "tables"
    ]
    for i in ignore:
        setattr(h2t, f"ignore_{i}", True)
    h2t.body_width = 0
    h2t.mark_code = False
    h2t.single_line_break = True
    return h2t.handle(html)


class EventSecurity(BookingSecurityBase):

    model = Event

    @classmethod
    def get_permissions(cls, user, booking):
        return get_permissions(user, booking)


@EventSecurity.decorate_actions
class EventActions(BookingActionsBase):
    model = Event
    form = EventForm
    resource_name = None
    resource_id_name = None
    url_name = "events"
    url_namespace = "event-calendar"
    booking_extra_fields = ["description", "room__name", "room_id", "url"]

    @staticmethod
    def booking_extra(booking, values):
        d, rn, rid, url = values
        booking["description"] = d
        booking["room"] = rid
        booking["room_name"] = rn
        booking["url"] = url

    def get_bookings(self, *args, **kwargs):
        ret = super().get_bookings(*args, **kwargs)
        bids = set()
        for resources in ret.values():
            for bookings in resources.values():
                for booking in bookings:
                    bids.add(booking["id"])
        b2users = defaultdict(set)
        for bid, uid in Event.users.through.objects.filter(
            event_id__in=bids
        ).values_list("event_id", "user_id"):
            b2users[bid].add(uid)

        b2groups = defaultdict(set)
        for bid, gid in Event.groups.through.objects.filter(
            event_id__in=bids
        ).values_list("event_id", "usergroup_id"):
            b2groups[bid].add(gid)

        for resources in ret.values():
            for bookings in resources.values():
                for booking in bookings:
                    booking["users"] = list(b2users[booking["id"]])
                    booking["groups"] = list(b2groups[booking["id"]])
        return ret

    @classmethod
    def format_time(cls, obj: Event):
        df = "%Y-%m-%d"
        return (
            obj.dbooked_from.strftime(df) if obj.whole_day
            else obj.booked_from.strftime(f"{df} %H:%M")
        )

    @classmethod
    def format_duration(cls, obj: Event) -> str:
        if obj.whole_day:
            if obj.dbooked_from == obj.dbooked_to:
                return "the whole day"
            else:
                days = obj.dbooked_to - obj.dbooked_from
                days += timedelta(days=1)
                return f"{days} days"
        else:
            minutes = (obj.booked_to - obj.booked_from).total_seconds() / 60
            hours = int(minutes // 60)
            minutes = int(round(minutes % 60))
            parts = [
                None if hours == 0 else   f"{hours} hour{'' if hours == 1 else 's'}",
                None if minutes == 0 else f"{minutes} minute{'' if minutes == 1 else 's'}",
            ]
            parts = filter(lambda x: x is not None, parts)
            return " and ".join(parts)

    def users_outside_groups(self, obj, users, groups):
        if not groups:
            return users
        res = set()
        # gmap = {g.pk: g for g in groups}
        gid_set = {g.pk for g in groups}
        umap = {u.pk: u for u in users}
        u2gs = defaultdict(set)
        for uid, gid in UserToGroup.objects.filter(
            user_id__in=[u.pk for u in users]
        ).values_list("user_id", "usergroup_id"):
            u2gs[uid].add(gid)
        for uid, gids in u2gs.items():
            if not gids & gid_set:
                res.add(umap[uid])
        return res

    def alert_users(self, form: BookingFormBase):
        obj: Event = form.instance
        if obj.parent and form.repeat_mode == "all":
            obj = obj.parent

        all_groups = obj.groups.all()
        _users = obj.users.all()
        users = set([obj.user, *_users])
        invite = self.users_outside_groups(
            obj,
            users - set([*form.init_users, obj.user]),
            all_groups,
        )

        # usrs = set([obj.user, *users])
        cu = get_current_user()
        # if cu in usrs:
        #     usrs.remove(cu)
        n = Notify(users)
        link = self.booking_link(obj.booked_from or obj.dbooked_from, obj)

        # cal = ics.Calendar()
        calendar = icalendar.Calendar()

        ev = icalendar.Event()
        ev.add("summary", obj.label)
        ev.add("created", timezone.now())
        ev.add("description", html_text(obj.description.replace("\r\n", "\n")))
        ev.add("dtstart", obj.booked_from or obj.dbooked_from)
        ev.add("dtend", obj.booked_to or obj.dbooked_to)
        for u in users:
            attendee = icalendar.vCalAddress(f"MAILTO:{u.email}")
            attendee.params["name"] = u.fullname
            ev.add("attendee", attendee)
            # ev.add_attendee(ics.Attendee(u.email, u.fullname))
        reps = [
            *(getattr(form, "repeat_changed_objects", None) or []),
            *(getattr(form, "repeat_objects", None) or []),
        ]
        # reps = Event.objects.filter(parent=obj, rejected__isnull=True).exclude(pk=obj.pk).count()
        bf = obj.booked_from or obj.dbooked_from
        assert bf is not None
        if reps:
            assert obj.period is not None
            wd = rrule.weekday(bf.weekday())
            wd_ord = (bf.day - 1) // 7 + 1

            pmap = {
                "daily": ["FREQ=DAILY"],
                "weekly": ["FREQ=WEEKLY"],
                "eoweek": ["FREQ=WEEKLY", "INTERVAL=2"],
                "monthly": ["FREQ=MONTHLY"],
                "monthly_ord": ["FREQ=MONTHLY", f"BYDAY={wd_ord}{wd}"],
                "monthly_last": ["FREQ=MONTHLY", f"BYDAY=-1{wd}"],
                "quarterly": ["FREQ=MONTHLY", "INRTERVAL=3", f"BYDAY={wd_ord}{wd}"],
                "semianually": ["FREQ=MONTHLY", "INRTERVAL=6", f"BYDAY={wd_ord}{wd}"],
                "yearly": ["FREQ=YEARLY"],
            }

            ext = [f"COUNT={len(reps) + 1}"]
            period = obj.period
            if period.startswith("eomonthly"):
                ext.append("INTERVAL=2")
                period = period[2:]
            attrs = pmap[period]
            attrs.extend(ext)

            ev.add("RRULE", ";".join(attrs))
        calendar.add_component(ev)
        # cal.events.add(ev)
        cal_file = io.StringIO(calendar.to_ical().decode("utf-8"))
        cal_file.filename = "calendar.ics"
        cal_file.title = "Calendar"
        cal_file.content_type = "text/calendar"

        event_type = dict(obj._meta.get_field("type").get_choices()).get(obj.type, "event")
        if obj.room:
            room_msg = f" in {obj.room}"
        else:
            room_msg = ""

        if invite:
            msg = f"{obj.user.fullname} invites you to {event_type.lower()}: {obj.label}"
            msg += f"\nScheduled at {self.format_time(obj)} for {self.format_duration(obj)}{room_msg}"
            n.add(
                [*invite], "event_calendar.notification",
                {
                    "message": "{}\n\n{}".format(msg, link),
                    "slack": "{}\n<{}|Got to event>".format(msg, link)
                },
                [cal_file]
            )

        gmsg = {
            "message": f"{cu.fullname} added new group event {obj.label} {link}",
            "slack": f"{cu.fullname} added new group event: <{link}|{obj.label}>",
            "email-html": (
                f"<b>{cu.fullname}</b> added new group event: <a href='{link}'>{obj.label}</a>"
            ),
        }

        notify_groups(
            set(all_groups) - form.init_groups,
            gmsg,
            [cal_file], n
        )
        # for grp in set(all_groups) - form.init_groups:

        # time changed
        if not form.new and (form.init_bf != bf or form.repeat_changed):
            nt = self.format_time(obj)
            msg = (
                f"{cu.fullname} changed starting time of {event_type} {{}} "
                f"to {nt}"
            )
            slack_msg = msg.format(f"<{link}|{obj.label}>")

            message = {
                "message": "{}\n\n{}".format(msg.format(obj.label), link),
                "slack": slack_msg,
                "email-html": msg.format(
                    f"<a href='{link}'>{obj.label}</a>"
                )
            }

            users_notify = self.users_outside_groups(obj, users, all_groups)
            if users_notify:
                n.add(
                    list(users_notify), "event_calendar.notification",
                    message,
                    [cal_file]
                )
            notify_groups(all_groups, message, [cal_file], n)
        n.send()

        return obj

    def booking_added(self, type, forms: list[BookingFormBase], objects):
        self.alert_users(forms[0])

    def booking_changed(self, type, forms: list[BookingFormBase], objs):
        self.alert_users(forms[0])

    def booking_deleted(self, type, booking):
        _users = booking.users.all()
        users = set([booking.user, *_users])
        cu = get_current_user()
        users -= {cu}
        msg = {
            "message": (
                f"{cu.fullname} cancelled event {booking.label} on {self.format_time(booking)}"
                f"{f': {booking.rejected_reason}' if booking.rejected_reason else ''}"
            )
        }
        all_groups = booking.groups.all()
        notify_groups(all_groups, msg)
        user_alert = self.users_outside_groups(booking, users, all_groups)
        if user_alert:
            n = Notify(user_alert)
            n.add(True, "event_calendar.notification", msg)
            n.send()


class ICSView(View):

    def post(self, req):
        res = []
        warnings = []
        try:
            f = req.FILES.get("calendar")
            # c = f.read().decode("utf-8")
            calendar = icalendar.Calendar.from_ical(f.read())

            # cal = ics.Calendar(c)
            evts = list(calendar.events)
            evts.sort(key=lambda e: e.start)
            for evt in evts:
                attendees = evt.get("attendee")
                if attendees and not isinstance(attendees, list):
                    attendees = [attendees]
                    emails = [att.email for att in attendees if att.email]
                else:
                    emails = []
                users = []
                if emails:
                    users = list(
                        User.objects.filter(email__in=emails).values_list("pk", flat=True)
                    )
                desc = evt.get("description")
                if desc:
                    t2h = Text2HTML(desc)
                    desc = t2h.convert()

                evt_res = {
                    "label": evt.get("summary"),
                    "description": desc,
                    "date": evt.start.isoformat(),
                    "duration": round((evt.end - evt.start).total_seconds() / 3600, 1),
                    "users": users,
                }

                reps = evt.get("rrule")
                pch = Event.PeriodChoices
                try:
                    if reps:
                        count = reps.get("count")
                        if count:
                            count = count[0]
                            evt_res["repetitions"] = count
                        else:
                            evt_res["endless"] = True
                        freq = reps.get("freq")[0]
                        interval = reps.get("interval")
                        if interval:
                            interval = interval[0]
                        byday = reps.get("byday")
                        if byday:
                            byday = byday[0]
                        period = None
                        if freq == "DAILY":
                            if interval or byday:
                                raise Exception("nope")
                            period = pch.daily
                        elif freq == "WEEKLY":
                            if byday or (interval and interval not in {1, 2}):
                                raise Exception("nope")
                            period = pch.eoweek if interval == 2 else pch.weekly
                        elif freq == "MONTHLY":
                            prefix = ""
                            suffix = ""
                            # period = None
                            if interval and interval != 1:
                                if interval == 2:
                                    prefix = "eo"
                                elif interval == 3:
                                    period = "quarterly"
                                elif interval == 6:
                                    period = "semianually"
                                else:
                                    raise Exception("nope")
                            if byday:
                                if byday.startswith("-1"):
                                    suffix = "_last"
                                elif byday[0] in {"1", "2", "3", "4"}:
                                    suffix = "_ord"
                                else:
                                    raise Exception("nope")

                            if not period:
                                period = f"{prefix}monthly{suffix}"

                        if period:
                            evt_res["period"] = period
                            evt_res["repeat"] = True

                except Exception:
                    logger.info("Incompatible reoccurence", exc_info=True)
                    warnings.append("Incompatible reoccurence")
                res.append(evt_res)

        except Exception as e:
            logger.warning("Calendar view failed", exc_info=True)
            return JsonResponse({
                "status": False,
                "error": str(e),
            })

        return JsonResponse({
            "status": True, "events": res, "warnings": warnings,
        })


class EventsView(BookingViewBase):
    app = "events"
    title = "Events"
    form = EventForm
    url_name = "events"
    url_namespace = "event-calendar"
    actions = EventActions
    module = "eventCalendar"

    @staticmethod
    def get_resources():
        return False

    @classmethod
    def get_urls(cls):
        ret = super().get_urls()
        ret.extend([
            path("reminders/<int:pk>", ReminderView.as_view(), name="reminder"),
            path("ics", ICSView.as_view(), name="ics")
        ])

        return ret


class ReminderView(View):
    def get(self, req, pk):
        evt = Event.objects.get(pk=pk)
        reminders = evt.reminder_set.filter(
            Q(user__isnull=True) | Q(user=self.request.user)
        ).order_by("time")
        res = []
        for r in reminders:
            rem = r.as_json(False, False, False)
            rem["reminder_for"] = "me" if r.user else "all"
            res.append(rem)
        return JsonResponse({
            "reminders": res
        })

    @transaction.atomic
    def post(self, req, pk):
        reminders = json.loads(req.POST["reminders"])
        event = Event.objects.get(pk=pk)
        manage_event_reminders(req.user, event, reminders)
        return JsonResponse({"status": True})
