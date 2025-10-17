from datetime import timedelta, time, datetime
from collections import defaultdict

from django import forms
from django.utils import timezone
from django.conf import settings
from django.db import transaction
from django.apps import apps
from django.contrib.auth import get_user_model

from screenx.forms import ModelField, ModelMultipleField
from screenx.celery import app
# from screenx.models import Location
from sxbooking.forms import BookingFormBase, check_resource_available

from .models import Event, Reminder
from .tasks import fire_reminder

User = get_user_model()

CHECK_INTERVAL = settings.EVENTS_CALENDAR_REMINDER_CHECK_INTERVAL


def get_permissions(user, booking=None):
    return {
        "book": True,
        "request": False,
        "approve": False,
        "administrate": False,
        "modify_others": user.has_perm("event_calendar.modify_others_events"),
        "change_user": False,
        "user_id": user.pk,
    }


def countdown_reminder(robj):
    if (robj.time - timezone.now()).total_seconds() < CHECK_INTERVAL:

        def fire():
            ares = fire_reminder.apply_async((robj.pk, ), eta=robj.time)
            robj.task = ares.id
            robj.save()

        transaction.on_commit(fire)


def can_edit(event, user):
    return event.user == user or get_permissions(user, event)["modify_others"]


def check_reminder(robj, evt, user, r=None):
    if not robj.user and not can_edit(evt, user):
        return
    attrs = ["unit", "ammount", "ammount_time"]
    changed = False
    if r:
        for attr in attrs:
            if getattr(robj, attr) != r.get(attr, ""):
                changed = True
                setattr(robj, attr, r.get(attr) or "")

    if evt.whole_day:
        ctz = timezone.get_current_timezone()

        td = evt.dbooked_from - timedelta(days=robj.ammount)
        try:
            h, m = robj.ammount_time.split(":")
            t = time(hour=int(h), minute=int(m))
        except (ValueError, TypeError):
            t = time(hour=12)
        rtime = datetime.combine(td, t, ctz)
    else:
        rtime = evt.booked_from - timedelta(**{robj.unit: robj.ammount})
    if rtime != robj.time:
        changed = True

    if changed:
        if robj.task:
            app.control.revoke(robj.task, terminate=True)
            robj.task = None
        robj.time = rtime
        robj.save()
        countdown_reminder(robj)


def manage_event_reminders(user, event, reminders, evt_changed=False, user_cache=None):
    user_cache = user_cache or {}
    rids = {r["id"] for r in reminders if "id" in r}
    rids = set()
    current_map = {}
    nu = []
    for r in reminders:
        if "id" in r:
            rids.add(r["id"])
            current_map[r["id"]] = r
        else:
            nu.append(r)

    to_del = []
    ce = can_edit(event, user)
    for cr in Reminder.objects.filter(event=event):
        if cr.pk not in rids:
            if cr.user is None and ce:
                to_del.append(cr)
            elif cr.user == user:
                to_del.append(cr)
            elif evt_changed:
                check_reminder(cr, event, user)
        else:
            check_reminder(cr, event, user, current_map[cr.pk])

    for d in to_del:
        if d.task:
            app.control.revoke(d.task, terminate=True)
        d.delete()
    for n in nu:
        euser = None
        rf = n.get("reminderFor")
        if rf == "me":
            euser = user
        elif isinstance(rf, int):
            if rf not in user_cache:
                user_cache[rf] = User.objects.get(pk=rf)
            euser = user_cache[rf]
        r = Reminder(
            event=event,
            user=euser
        )
        check_reminder(r, event, user, n)


class EventForm(BookingFormBase):
    default_error_messages = {
        "not_available": "Room is not available for this time"
    }

    class Meta:
        model = Event
        field_classes = {
            "user": ModelField,
            "users": ModelMultipleField,
            "groups": ModelMultipleField,
            "room": ModelField,
        }
        exclude = ["parent", "rejected_by"]

    reminders = forms.JSONField(initial=[], required=False)

    @classmethod
    def get_permissions(cls, user):
        return get_permissions(user)

    def check_resource_available(self, *args, **kwargs):
        room = self.cleaned_data.get("room")
        if apps.is_installed("screenx.room_booking") and room:
            from screenx.room_booking.models import RoomBooking
            return check_resource_available(
                RoomBooking, room, self.timezone, *args, **kwargs
            ) and check_resource_available(
                Event, room, self.timezone, *args, resource_name="room",
                **kwargs
            )
        return True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.new = self.instance.pk is None
        self.init_users = set() if self.new else set(
            self.instance.users.all()
        )
        self.init_groups = set() if self.new else set(self.instance.groups.all())
        self.init_bf = (
            None if self.new else self.instance.booked_from or self.instance.dbooked_from
        )
        self.fields["label"].required = True
        self.init_description = self.instance.description

    def save(self, *args, **kwargs):
        saved_reminders = {}
        if getattr(self, "edit_repeat", False) and self.edit_repeat["type"] == "replace":
            reminders = defaultdict(list)
            for a, at, u, uid, eid in Reminder.objects.filter(
                event__in=self.edit_repeat["delete"]
            ).values_list("ammount", "ammount_time", "unit", "user_id", "event_id"):
                reminders[eid].append({
                    "ammount": a, "ammount_time": at, "unit": u, "reminderFor": uid
                })
            # preserve reminders
            for (idx, td) in enumerate(self.edit_repeat["delete"]):
                saved_reminders[idx] = reminders[td.pk]
        obj = super().save(*args, **kwargs)
        manage_event_reminders(self.user, obj, self.cleaned_data["reminders"], not self.new)
        cusers = set(self.cleaned_data["users"])
        users_add = cusers - self.init_users
        users_remove = self.init_users - cusers
        cgroups = set(self.cleaned_data["groups"])
        grp_add = cgroups - self.init_groups
        grp_remove = self.init_groups - cgroups
        backup_reminders = []
        for r in self.cleaned_data["reminders"]:
            if r.get("reminderFor") == "all":
                br = {}
                for k, v in r.items():
                    if k != "id":
                        br[k] = v
                backup_reminders.append(br)

        uc = {}
        for idx, robj in enumerate(self.repeat_objects):
            if self.new:
                manage_event_reminders(
                    self.user, robj, self.cleaned_data["reminders"], not self.new
                )
            else:
                rs = False
                if idx in saved_reminders:
                    srs = saved_reminders[idx]
                    if (
                        (robj.whole_day and srs[0].get("ammount_time"))
                        or (not robj.whole_day and not srs[0].get("ammount_time"))
                    ):
                        manage_event_reminders(
                            self.user, robj, srs, not self.new, uc
                        )
                        rs = True
                if not rs and backup_reminders:
                    manage_event_reminders(
                        self.user, robj, backup_reminders, not self.new, uc
                    )

        changed_desc = self.init_description != obj.description
        for robj in self.repeat_changed_objects:
            if users_add:
                robj.users.add(*users_add)
            if users_remove:
                robj.users.remove(*users_remove)
            if grp_add:
                robj.groups.add(*grp_add)
            if grp_remove:
                robj.groups.remove(*grp_remove)
            if changed_desc:
                robj.description = obj.description
                robj.save()

        return obj
