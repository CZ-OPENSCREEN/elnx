import datetime
from django import forms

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

    date = forms.DateField(widget=forms.HiddenInput)
    start = forms.TimeField(label="Start time")
    duration = forms.FloatField(label="Duration [hours]", initial=2, min_value=0.1, max_value=48)

    def clean(self):
        try:
            d = self.cleaned_data
            booked_from = datetime.datetime.combine(d["date"], d["start"])
            booked_to = booked_from + datetime.timedelta(hours=d["duration"])
            d["booked_from"] = booked_from
            d["booked_to"] = booked_to
            d["user"] = self.user
        except Exception:
            pass
