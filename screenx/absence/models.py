from django.db import models
from django.contrib.auth import get_user_model
from sxbooking.models import BookingBase, set_type_choices, BookingTypesBase, BOOKING_TYPES, BookingChoice
# from sxassay.models import Location

User = get_user_model()


# class RoomBookingChoices(BookingTypesBase):

#     B = "booking", BOOKING_TYPES["booking"], "Booking"
#     R = "request", BOOKING_TYPES["request"], "Request"


# @set_type_choices(RoomBookingChoices, RoomBookingChoices.B)
# class Room(BookingBase):

#     resource = models.ForeignKey(Location, on_delete=models.CASCADE, verbose_name="Room")
#     description = models.TextField()


class AbsenceChoice(BookingChoice):
    """Because of str being immutable, it must be subclassed like this"""
    def __new__(cls, value, type=None, color=None, request_only=False):
        """
        @type is by default None only because otherwise there some problem with serialization
        """
        inst = super().__new__(cls, value, type, color)
        inst.request_only = request_only
        return inst


class AbsenceChoices(AbsenceChoice, models.Choices):

    RQ = "request", BOOKING_TYPES["request"], 'blue-10', "Request"
    SL = "sick-leave", BOOKING_TYPES["booking"], "red-7", "Sick leave"
    SD = "sick-day", BOOKING_TYPES["booking"], 'deep-orange-4', True, "Sick day",
    VA = "vacation", BOOKING_TYPES["booking"], "green-7", "Vacation"
    ML = "maternity-leave", BOOKING_TYPES["booking"], "pink", "Maternity leave"
    NC = "nursing-care", BOOKING_TYPES["booking"], "purple-8", "Nursing care"
    WT = "work-trip", BOOKING_TYPES["booking"], 'cyan-7', "Work trip"
    HO = "home-office", BOOKING_TYPES["booking"], 'blue-7', True, "Home office"


@set_type_choices(AbsenceChoices, AbsenceChoices.VA)
class Absence(BookingBase):
    class Meta:
        permissions = [
            ("approve", "Can approve absence"),
        ]

    resource = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="absence_resource"
    )
    request_for = models.CharField(
        max_length=32,
        choices=AbsenceChoices.choices, blank=True, default=""
    )
    note = models.TextField(default="", blank=True)
