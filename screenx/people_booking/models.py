from django.db import models
from django.contrib.auth import get_user_model
from sxbooking.models import BookingBase, set_type_choices, BOOKING_TYPES, BookingChoice
from screenx.models import Project, ScreenxModel
# from sxassay.models import Location

User = get_user_model()


class PeopleBookingChoice(BookingChoice):
    """Because of str being immutable, it must be subclassed like this"""
    def __new__(cls, value, type=None, color=None, request_only=False):
        """
        @type is by default None only because otherwise there some problem with serialization
        """
        inst = super().__new__(cls, value, type, color)
        inst.request_only = request_only
        return inst


class PeopleBookingChoices(PeopleBookingChoice, models.Choices):

    RQ = "request", BOOKING_TYPES["request"], "Request"
    B = "booking", BOOKING_TYPES["booking"], "Booking"


class Subject(ScreenxModel):

    label = models.CharField(max_length=64)

    color = models.CharField(max_length=64, default="primary")

    def __str__(self):
        return self.label


@set_type_choices(PeopleBookingChoices, PeopleBookingChoices.RQ)
class PeopleBooking(BookingBase):

    resource = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="+",
        verbose_name="Wants to book time of"
    )
    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, blank=True, null=True)
    note = models.TextField(default="", blank=True)
    project = models.ForeignKey(
        Project, on_delete=models.CASCADE,
        verbose_name="for project", null=True, blank=True
    )
