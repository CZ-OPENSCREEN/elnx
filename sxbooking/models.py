from django.db import models
from django.contrib.auth import get_user_model

from screenx.models import ScreenxModel

User = get_user_model()

BOOKING_TYPES = {
    "booking": "booking",
    "maintenance": "maintenance",
    "failure": "failure",
    "request": "request",
}

BOOKING_TYPE_COLORS = {
    "booking": "primary",
    "maintenance": "accent",
    "failure": "negative",
    "request": "info",
}


class BookingChoice(str):  # noqa: FURB189
    """Because of str being immutable, it must be subclassed like this"""
    __slots__ = ('color', 'type')
    type: str | None
    color: str | None
    def __new__(cls, value, type: str | None = None, color: str | None = None):
        """
        @type is by default None only because otherwise there some problem with serialization
        """
        inst = super().__new__(cls, value)
        inst.type = type
        inst.color = color or BOOKING_TYPE_COLORS.get(type) or "primary"
        return inst


class BookingTypesBase(BookingChoice, models.Choices):
    pass


def set_type_choices(choices, default):

    def ret(cls):
        cls.BookingTypes = choices
        ft = cls._meta.get_field("type")
        ft.choices = choices.choices
        ft.default = default
        return cls
    return ret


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

    class BookingTypes(BookingTypesBase):

        B = "booking", BOOKING_TYPES["booking"], "Booking"
        M = "maintenance", BOOKING_TYPES["maintenance"], "Maintenance"
        F = "failure", BOOKING_TYPES["failure"], "Device failure"
        R = "request", BOOKING_TYPES["request"], "Booking request"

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

    rejected_by = models.ForeignKey(
        User, blank=True, null=True, on_delete=models.SET_NULL,
        related_name="+"
    )

    rejected_date = models.DateTimeField(blank=True, null=True)

    rejected_reason = models.TextField(default="", blank=True)

    modified = models.DateTimeField(auto_now=True)
