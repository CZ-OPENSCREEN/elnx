from django.db import models
from django.contrib.auth import get_user_model

from screenx.models import ScreenxModel

from sxassay.models import Device, Experiment, Project  # , DeviceGroup
User = get_user_model()


class BookingBase(ScreenxModel):
    class Meta:
        abstract = True

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    booked_from = models.DateTimeField(blank=True, null=True)
    booked_to = models.DateTimeField(blank=True, null=True)

    dbooked_from = models.DateField(blank=True, null=True)
    dbooked_to = models.DateField(blank=True, null=True)

    whole_day = models.BooleanField(blank=True, default=False)

    label = models.CharField(max_length=128, default="", blank=True)

    class BookingTypes(models.TextChoices):

        B = "booking", "Booking"
        M = "maintenance", "Maintenance"
        F = "failure", "Device failure"
        R = "request", "Booking request"

    type = models.CharField(
        verbose_name="Booking type",
        max_length=32,
        choices=BookingTypes.choices,
        default=BookingTypes.B,
    )

    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE,
        null=True, default=None,
    )

    class PeriodChoices(models.TextChoices):
        daily = "daily", "Daily"
        weekly = "weekly", "Weekly"
        eoweek = "eoweek", "Every other week"
        monthly = "monthly", "Monthly"
        monthly_ord = "monthly_ord", "Monthly"
        monthly_last = "monthly_last", "Monthly"
        eomonthly = "eomonthly", "Every other month"
        eomonthly_ord = "eomonthly_ord", "Every other month"
        eomonthly_last = "eomonthly_last", "Every other month"
        quarterly = "quarterly", "Quarterly"
        semianually = "semianually", "Semianually"
        yearly = "yearly", "Yearly"

    period = models.CharField(
        max_length=32,
        null=True,
        choices=PeriodChoices.choices,
        blank=True,
    )

    repetitions = models.IntegerField(
        default=1, blank=True,
    )

    rejected = models.BooleanField(
        default=False, blank=True
    )

    rejected_reason = models.TextField(default="", blank=True)

    modified = models.DateTimeField(auto_now=True)


class DeviceBooking(BookingBase):

    class Meta:

        permissions = [
            ("create_booking", "Can create booking"),
            ("request_booking", "Can request booking"),
            ("administerate_booking", "Can administrate booking"),
            ("modify_others_booking", "Can modify others booking"),
            ("change_booking_user", "Can change booking user"),
            ("approve_booking", "Can approve any booking"),
            ("approve_booking_device", "Can approve booking for assigned device"),

        ]

    device = models.ForeignKey(
        Device,
        on_delete=models.CASCADE,
        null=True, blank=True,
    )

    experiment = models.ForeignKey(
        Experiment, on_delete=models.SET_NULL,
        null=True, blank=True
    )

    project = models.ForeignKey(
        Project, on_delete=models.SET_NULL,
        null=True, blank=True
    )

    room_restriction = models.BooleanField(
        default=False, verbose_name="Restrict room access", blank=True
    )

    restriction_label = models.CharField(
        max_length=64, verbose_name="Room restriction label", blank=True
    )

    def __str__(self):
        return f"{self.pk} {self.device_id} {self.type}: {self.booked_from}-{self.booked_to}"
