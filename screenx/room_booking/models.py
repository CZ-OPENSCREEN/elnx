from django.db import models

from sxbooking.models import BookingBase, BookingTypesBase, BOOKING_TYPES, set_type_choices


class RoomBookingChoices(BookingTypesBase):

    B = "booking", BOOKING_TYPES["booking"], "Booking"
    R = "request", BOOKING_TYPES["request"], "Request"


@set_type_choices(RoomBookingChoices, RoomBookingChoices.B)
class RoomBooking(BookingBase):

    resource = models.ForeignKey("screenx.Location", on_delete=models.CASCADE, verbose_name="Room")
