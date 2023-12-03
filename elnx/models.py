from django.db import models

from screenx.models import ScreenxModel, Manufacturer
from sxbooking.models import BookingBase


class Device(ScreenxModel):

    manufacturer = models.ForeignKey(Manufacturer, on_delete=models.PROTECT)
    name = models.CharField(max_length=64)

    def __str__(self):
        return f"{self.manufacturer.name} {self.name}"


class DeviceBooking(BookingBase):

    class Meta:
        permissions = [
            ("create_booking", "Can create booking"),
            ("request_booking", "Can request booking"),
            ("administerate_booking", "Can administrate booking"),
            ("modify_others_booking", "Can modify others booking"),
            ("change_booking_user", "Can change booking user"),
            ("approve_booking", "Can approve any booking"),
        ]

    resource = models.ForeignKey(Device, verbose_name="Device", on_delete=models.PROTECT)
    note = models.TextField(blank=True, default="")
