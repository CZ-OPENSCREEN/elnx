import datetime

from django import forms
from django.core.exceptions import PermissionDenied

from screenx.forms import ModelField

from .models import DeviceBooking
from .utils import permissions


class DeviceBookingForm(forms.ModelForm):

    class Meta:
        model = DeviceBooking
        fields = [
            "label", "duration", "device", "booked_from", "booked_to", "user",
            "experiment", "project", "type"
        ]
        widgets = {
            "device": forms.HiddenInput,
            "user": forms.HiddenInput,
        }

        field_classes = {
            "device": ModelField,
            "user": ModelField,
            "experiment": ModelField,
            "project": ModelField,
        }

    def __init__(self, user=None, *args, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    duration = forms.FloatField(
        label="Duration [hours]", initial=2, min_value=0.5, max_value=48, required=False
    )

    def check_device_available(self, device, tfrom, tto, instance=None):
        q = DeviceBooking.objects.filter(
            booked_from__lt=tto, booked_to__gte=tfrom, device=device
        )
        if instance:
            q = q.exclude(pk=instance.pk)
        return q.count() == 0

    def clean(self):
        perms = permissions(self.user)
        if not perms["book"]:
            raise PermissionDenied()

        if self.instance and self.instance.user != self.user and not perms["modify_others"]:
            raise PermissionDenied()

        d = self.cleaned_data
        proj = d.get("project")
        exp = d.get("experiment")

        DBT = DeviceBooking.BookingTypes

        booking_type = DBT.B
        bt = d["type"]
        if bt:
            bt = DeviceBooking.BookingTypes(bt)
        else:
            bt = booking_type

        if bt is not DBT.B and not perms["administrate"]:
            raise PermissionDenied()

        if bt is booking_type and not proj:
            self.add_error("project", self.fields["project"].error_messages["required"])

        if exp and proj:
            if exp.project_id != proj.pk:
                self.add_error("experiment", "Experiment desn't belong to the project")

        try:
            duration = d.get("duration")
            booked_from = d["booked_from"]
            booked_to = None
            if duration:
                booked_to = booked_from + datetime.timedelta(hours=d["duration"])
            else:
                booked_to = d["booked_to"]
            if not booked_to:
                for f in ["duration", "booked_to"]:
                    self.add_error(f, self.fields[f].error_messages["required"])
            if(
                bt is not DeviceBooking.BookingTypes.F  # failure don't check for availabality
                and not self.check_device_available(
                    d["device"], booked_from, booked_to, self.instance
                )
            ):
                self.add_error("booked_from", "Device is not available for this time")
            if booked_to <= booked_from:
                self.add_error("booked_to", "End time must be > than start time")
            d["booked_from"] = booked_from
            d["booked_to"] = booked_to
            d["user"] = self.user
        except Exception:
            pass
