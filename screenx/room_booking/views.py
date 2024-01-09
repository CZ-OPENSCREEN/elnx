from sxbooking.views import BookingActionsBase, BookingViewBase, BookingSecurityBase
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
