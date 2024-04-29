# from django import forms

from sxbooking.forms import BookingFormBase  # , BOOKING_TYPES
from screenx.forms import ModelField
from .models import PeopleBooking
from screenx.models import Project


def get_permissions(user, booking=None):
    return {
        "book": True,
        "request": True,
        "approve": user.has_perm("absence.approve"),
        "administrate": False,
        "modify_others": False,
        "change_user": False,
        "user_id": user.pk,
    }


class PeopleBookingForm(BookingFormBase):

    class Meta:
        model = PeopleBooking

        field_classes = {
            "resource": ModelField,
            "user": ModelField,
            "project": ModelField,
        }

        exclude = ["parent", "rejected_by"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial["resource"] = self.user.pk
        self.fields["project"].queryset = Project.objects.all()
        # tf = self.fields['type']
        # tf.choices = [PeopleBooking.BookingTypes.RQ]

    @classmethod
    def get_permissions(cls, user):
        return get_permissions(user)

    def check_resource_available(self, *args, **kwargs):
        return True
