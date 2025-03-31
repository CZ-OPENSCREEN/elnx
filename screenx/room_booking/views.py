import datetime

from django.apps import apps

from sxbooking.views import BookingActionsBase, BookingViewBase, BookingSecurityBase
from sxbooking import utils
from screenx.models import Location

from .models import RoomBooking
from .forms import RoomBookingForm, room_permissions


class RoomBookingSecurity(BookingSecurityBase):

    model = RoomBooking

    @classmethod
    def get_permissions(cls, user, booking):
        return room_permissions(user, booking)


@RoomBookingSecurity.decorate_actions
class RoomBookingActions(BookingActionsBase):
    model = RoomBooking
    form = RoomBookingForm
    url_name = "room-booking"
    # url_namespace = "room-booking"

    def get_bookings(self, *args, **kwargs):
        ret = super().get_bookings(*args, **kwargs)
        if apps.is_installed("screenx.event_calendar"):
            from screenx.event_calendar.models import Event, EventChoices
            _, date_from, date_to, *rest = args

            def extra(b, e):
                b["external"] = True
                b["bookingLink"] = utils.booking_link(
                    self.request, datetime.datetime.fromisoformat(b["date"]),
                    "events", "event-calendar", booking=b["id"]
                )
                bt = EventChoices(b["type"])
                b["color"] = bt.color
                b["typeLabel"] = bt.label

            eret = utils.get_bookings(
                Event, date_from, date_to, "room",
                custom_filter=lambda b: b.filter(room__isnull=False),
                extra=extra

            )
            for k, resources in eret.items():
                for rid, vals in resources.items():
                    if rid not in ret[k]:
                        ret[k][rid] = vals
                    else:
                        ret[k][rid].extend(vals)
                        ret[k][rid].sort(key=utils.sort_bookings(self.timezone))
        return ret


class RoomBookingView(BookingViewBase):
    app = "room_booking"
    title = "Room booking"
    form = RoomBookingForm
    url_name = "room-booking"
    # url_namespace = "room-booking"
    actions = RoomBookingActions
    module = "roomBooking"

    @staticmethod
    def get_resources():
        return [
            {
                "id": pk,
                "label": f"{name}{f' ({number})' if number else ''}",
            }
            for pk, name, number in Location.objects.filter(bookable=True).values_list(
                "pk", "name", "number"
            )
        ]
