from sxbooking.forms import BookingFormBase

from screenx.forms import ModelField

from .models import RoomBooking


def room_permissions(user, booking=None):
    return {
        "book": True,
        "request": False,
        "approve": False,
        "administrate": False,
        "modify_others": False,
        "change_user": False,
        "user_id": user.pk,
    }


class RoomBookingForm(BookingFormBase):

    class Meta:
        model = RoomBooking
        field_classes = {
            "resource": ModelField,
            "user": ModelField,
        }
        exclude = ["parent", "rejected_by"]

    @classmethod
    def get_permissions(cls, user):
        return room_permissions(user)
