from django.db import models
from django.db.models import Q

from django_utils.middleware import get_current_user

from screenx.models import ScreenxModel, Manufacturer, UserGroup, AutocompleteConfig
from sxbooking.models import BookingBase


class DeviceManager(models.Manager):

    def get_queryset(self):
        queryset = super().get_queryset()
        user = get_current_user()
        if user.is_anonymous:
            return queryset.none()
        if not user.is_superuser:
            grps = user.user_groups.all()
            queryset = queryset.filter(
                Q(groups__in=grps) | Q(group__in=grps)
            ).distinct().select_related()
        return queryset


class Device(ScreenxModel):

    objects = DeviceManager()
    objects_all = models.Manager()

    autocomplete_config = AutocompleteConfig(
        fields=["name", "pk"],
        perms=("elnx.add_devicebooking",),
    )

    manufacturer = models.ForeignKey(Manufacturer, on_delete=models.PROTECT)
    name = models.CharField(max_length=64)
    in_service = models.BooleanField(default=True)
    group = models.ForeignKey(UserGroup, on_delete=models.PROTECT)
    groups = models.ManyToManyField(
        UserGroup, related_name="device_share_set", blank=True,
        verbose_name="Shared with groups"
    )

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
