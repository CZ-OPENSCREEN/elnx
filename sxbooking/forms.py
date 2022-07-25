import datetime

from django import forms
# from django.db.models import Q
from django.utils import timezone

from screenx.forms import ModelField

from .models import DeviceBooking


class DeviceBookingForm(forms.ModelForm):

    class Meta:
        model = DeviceBooking
        fields = [
            "label", "date", "start", "duration", "device", "booked_from", "booked_to", "user",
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

    date = forms.DateField()
    start = forms.TimeField(label="Start time")
    duration = forms.FloatField(label="Duration [hours]", initial=2, min_value=0.5, max_value=48)

    def check_device_available(self, device, tfrom, tto, instance=None):
        q = DeviceBooking.objects.filter(
            booked_from__lt=tto, booked_to__gte=tfrom, device=device
        )
        if instance:
            q = q.exclude(pk=instance.pk)
        return q.count() == 0

    def clean(self):

        d = self.cleaned_data
        proj = d.get("project")
        exp = d.get("experiment")

        booking_type = DeviceBooking.BookingTypes.B
        bt = d["type"]
        if bt:
            bt = DeviceBooking.BookingTypes[bt]
        else:
            bt = booking_type
        if bt is booking_type and not proj:
            self.add_error("project", self.fields["project"].error_messages["required"])

        if exp and proj:
            if exp.project_id != proj.pk:
                self.add_error("experiment", "Experiment desn't belong to the project")

        try:
            booked_from = datetime.datetime.combine(
                d["date"], d["start"], timezone.get_current_timezone()
            )
            booked_to = booked_from + datetime.timedelta(hours=d["duration"])
            if not self.check_device_available(d["device"], booked_from, booked_to, self.instance):
                self.add_error("start", "Device is not available for this time")
            d["booked_from"] = booked_from
            d["booked_to"] = booked_to
            d["user"] = self.user
        except Exception:
            pass
