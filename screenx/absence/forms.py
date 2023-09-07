from django import forms

from sxbooking.forms import BookingFormBase
from screenx.forms import ModelField
from .models import Absence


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


class AbsenceForm(BookingFormBase):

    class Meta:
        model = Absence

        field_classes = {
            "resource": ModelField,
            "user": ModelField,
        }
        widgets = {
            "resource": forms.HiddenInput,
        }
        exclude = ["parent"]

    def __init__(self, *args, **kwargs):
        if "initial" not in kwargs:
            kwargs["initial"] = {}
        kwargs["initial"]["whole_day"] = True
        kwargs["initial"]["resource"] = kwargs["user"].pk
        super().__init__(*args, **kwargs)

    @classmethod
    def get_permissions(cls, user):
        return get_permissions(user)

    def check_resource_available(self, *args, **kwargs):
        return True
