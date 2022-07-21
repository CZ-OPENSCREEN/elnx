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
            "label", "date", "start", "duration", "device", "booked_from", "booked_to", "user"
        ]
        widgets = {
            "device": forms.HiddenInput,
            "user": forms.HiddenInput,
        }

        field_classes = {
            "device": ModelField,
            "user": ModelField,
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
        try:
            d = self.cleaned_data
            booked_from = datetime.datetime.combine(
                d["date"], d["start"], timezone.get_current_timezone()
            )
            print(datetime.timedelta(hours=d["duration"]), d["duration"])
            booked_to = booked_from + datetime.timedelta(hours=d["duration"])
            if not self.check_device_available(d["device"], booked_from, booked_to, self.instance):
                self.add_error("start", "Device is not available for this time")
            d["booked_from"] = booked_from
            d["booked_to"] = booked_to
            d["user"] = self.user
        except Exception:
            pass
