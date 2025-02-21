from collections import defaultdict
import json

from django.core.mail import send_mail
from django.conf import settings
from django.views import View
from django.db.models import Q
from django.http import JsonResponse

from django_utils.urls import path

from sxbooking.views import BookingViewBase, BookingActionsBase, BookingSecurityBase

from .forms import EventForm, get_permissions, manage_event_reminders
from .models import Event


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
    booking_extra_fields = ["description"]
    url_name = "events"
    url_namespace = "event-calendar"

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
        for resources in ret.values():
            for bookings in resources.values():
                for booking in bookings:
                    booking["users"] = list(b2users[booking["id"]])
        return ret

    def alert_users(self, form):
        obj = form.instance
        users = set(obj.users.all())
        invite = users - form.init_users

        if invite:
            emails = [i.email for i in invite if i.email and i != obj.user]
            link = self.booking_link(obj.booked_from or obj.dbooked_from, obj)
            if emails:
                send_mail(
                    "ScreenX event invitation",
                    f"{obj.user.fullname} invites you to event: {obj.label}\n\n{link}",
                    from_email=obj.user.email or settings.DEFAULT_FROM_EMAIL,
                    recipient_list=emails
                )

        return obj

    def booking_added(self, type, forms, objects):
        self.alert_users(forms[0])

    def booking_changed(self, type, forms, objects):
        self.alert_users(forms[0])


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
    def get_urls(self):
        ret = super().get_urls()
        ret.extend([
            # path("reminders", ReminderView.as_view(), name="reminder"),
            path("reminders/<int:pk>", ReminderView.as_view(), name="reminder"),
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

    def post(self, req, pk):
        reminders = json.loads(req.POST["reminders"])
        event = Event.objects.get(pk=pk)
        manage_event_reminders(req.user, event, reminders)
        return JsonResponse({"status": True})
