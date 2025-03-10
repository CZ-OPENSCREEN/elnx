from django.apps import apps

from sxbooking.forms import BookingFormBase, check_resource_available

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

    def check_resource_available(self, *args, **kwargs):

        ret = super().check_resource_available(*args, **kwargs)
        if not ret:
            return ret
        if apps.is_installed("screenx.event_calendar"):
            resource = self.cleaned_data.get("resource")
            from screenx.event_calendar.models import Event
            return check_resource_available(
                Event, resource, self.timezone, *args, resource_name="room",
                **kwargs
            )
        return True
