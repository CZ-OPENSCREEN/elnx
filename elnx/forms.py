from django import forms

from sxbooking.forms import BookingFormBase

from screenx.forms import ModelField
from screenx.models import Manufacturer
from django_utils.middleware import get_current_user

from .models import DeviceBooking, Device


def get_permissions(user, booking=None):
    return {
        # "book": user.has_perm("elnx.create_booking"),
        "book": True,
        # "request": True,
        "request": False,
        "approve": user.has_perm("elnx.approve_booking"),
        "administrate": user.has_perm("elnx.administerate_booking"),
        "modify_others": user.has_perm("elnx.modify_others_booking"),
        "change_user": user.has_perm("elnx.change_booking_user"),
        "user_id": user.pk,
    }


class DeviceBookingForm(BookingFormBase):
    class Meta:
        model = DeviceBooking
        exclude = ['parent', "rejected_by"]
        field_classes = {
            "resource": ModelField,
            "user": ModelField,
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["resource"].queryset = Device.objects.all()

    @classmethod
    def get_permissions(cls, user):
        return get_permissions(user)


class DeviceForm(forms.ModelForm):
    class Meta:
        model = Device
        exclude = ("tags", )

    def __init__(self, *args, **kwargs):
        self.user = get_current_user()

        groups = self.user.user_groups.all().values_list("pk", flat=True)
        initial = kwargs.pop("initial", {})
        if not initial.get("groups"):
            initial["groups"] = list(groups)
        kwargs["initial"] = initial
        super().__init__(*args, **kwargs)

    def clean_groups(self):
        val = self.cleaned_data["groups"]
        if not self.user.is_superuser:
            if not (set(self.user.user_groups.all()) & set(val)):
                self.add_error("groups", "Device should be at least in one of your groups")
        return val


class ManufacturerForm(forms.ModelForm):
    class Meta:
        model = Manufacturer
        exclude = ("tags", )
