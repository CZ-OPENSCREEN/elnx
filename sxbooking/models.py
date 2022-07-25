from django.db import models
from django.contrib.auth import get_user_model

from screenx.models import ScreenxModel

from sxassay.models import Device, Experiment, Project
User = get_user_model()


class DeviceBooking(ScreenxModel):

    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    booked_from = models.DateTimeField(blank=True)

    booked_to = models.DateTimeField(blank=True)

    label = models.CharField(max_length=128, default="", blank=True)

    device = models.ForeignKey(
        Device,
        on_delete=models.CASCADE,
    )

    experiment = models.ForeignKey(
        Experiment, on_delete=models.SET_NULL,
        null=True, blank=True
    )

    project = models.ForeignKey(
        Project, on_delete=models.SET_NULL,
        null=True, blank=True
    )

    class BookingTypes(models.TextChoices):

        B = "booking", "Booking"
        M = "maintenance", "Maintenance"
        F = "failure", "Device failure"

    type = models.CharField(
        verbose_name="Booking type",
        max_length=32,
        choices=BookingTypes.choices,
        default=BookingTypes.B,
        blank=True,
    )

    parent = models.ForeignKey(
        "self", on_delete=models.CASCADE,
        null=True, default=None,
    )
