import datetime
from dateutil.relativedelta import relativedelta

from django import forms
from django.core.exceptions import PermissionDenied
from django.contrib.auth import get_user_model


from screenx.forms import ModelField

from .models import DeviceBooking
from .utils import permissions

User = get_user_model()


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

    repeat = forms.BooleanField(initial=False, label="Repeat", required=False)

    period = forms.ChoiceField(
        label="Period",
        choices=[
            ("daily", "Daily"),
            ("weekly", "Weekly"),
            ("monthly", "Monthly"),
            ("yearly", "Yearly"),
        ], initial="monthly", required=False
    )

    # repeat_end = forms.DateTimeField(label="Repeat end", required=False)
    repetitions = forms.IntegerField(min_value=1, max_value=200, initial=50)

    user = ModelField(User.objects.all(), label="User", required=False)

    def check_device_available(self, device, tfrom, tto, instance=None):
        q = DeviceBooking.objects.filter(
            booked_from__lt=tto, booked_to__gte=tfrom, device=device
        )
        if instance:
            q = q.exclude(pk=instance.pk)
        return q.count() == 0

    def clean_period(self):
        val = self.cleaned_data["period"]
        if val == "daily":
            return datetime.timedelta(days=1)
        elif val == "weekly":
            return datetime.timedelta(days=7)
        elif val == "monthly":
            return relativedelta(months=1)
        else:
            return relativedelta(years=1)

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

        if self.cleaned_data["user"] and not perms["change_user"]:
            raise PermissionDenied()

        if bt is booking_type and not proj:
            self.add_error("project", self.fields["project"].error_messages["required"])

        if d["repeat"]:
            if not d["period"]:
                self.add_error("period", self.fields["period"].error_messages["required"])
            # if d["repeat_end"] < d["booked_from"]:
            #     self.add_error("repeat_end", "End time must be > than start time")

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

            if d.get("repeat"):
                self.repetitions = []
                bf = booked_from
                bt = booked_to
                for x in range(d["repetitions"] - 1):
                    bf += d["period"]
                    bt += d["period"]
                    if self.check_device_available(d["device"], bf, bt):
                        self.repetitions.append((bf, bt))
                    else:
                        self.add_error("repetitions", "Clash with existing event")

            d["booked_from"] = booked_from
            d["booked_to"] = booked_to
            d["user"] = d.get("user") or self.user
        except Exception:
            pass

    def save(self, *args, **kwargs):
        obj = super().save(*args, **kwargs)
        self.repeat_objects = []
        if self.cleaned_data.get("repeat"):
            for bf, bt in self.repetitions:
                robj = DeviceBooking(parent=obj, booked_from=bf, booked_to=bt)
                for attr in [
                    "label", "device", "user",
                    "experiment", "project", "type"
                ]:
                    setattr(robj, attr, getattr(obj, attr))
                robj.save()
                self.repeat_objects.append(robj)
        return obj
