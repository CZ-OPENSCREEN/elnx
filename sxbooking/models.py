from django.db import models
from django.contrib.auth import get_user_model

from screenx.models import ScreenxModel

from sxassay.models import Device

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

    label = models.CharField(max_length=128)

    device = models.ForeignKey(
        Device,
        on_delete=models.CASCADE,
    )
