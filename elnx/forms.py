from sxbooking.forms import BookingFormBase

from screenx.forms import ModelField

from .models import DeviceBooking


def get_permissions(user, booking=None):
    return {
        "book": user.has_perm("tap.create_booking"),
        "request": True,
        "approve": user.has_perm("tap.approve_booking"),
        "administrate": user.has_perm("tap.administerate_booking"),
        "modify_others": user.has_perm("tap.modify_others_booking"),
        "change_user": user.has_perm("tap.change_booking_user"),
        "user_id": user.pk,
    }


class DeviceBookingForm(BookingFormBase):
    class Meta:
        model = DeviceBooking
        exclude = ['parent', "repeat"]
        field_classes = {
            "resource": ModelField,
            "user": ModelField,
        }

    @classmethod
    def get_permissions(cls, user):
        return get_permissions(user)
