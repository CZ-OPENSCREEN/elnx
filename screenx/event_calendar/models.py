from django.db import models
from django.contrib.auth import get_user_model
from sxbooking.models import BookingBase, set_type_choices, BOOKING_TYPES, BookingChoice
# from sxassay.models import Location

User = get_user_model()


class EventChoices(BookingChoice, models.Choices):

    OM = "online-meeting", BOOKING_TYPES["booking"], 'green-10', "Online meeting"
    MT = "meeting", BOOKING_TYPES["booking"], 'blue-10', "Meeting"


@set_type_choices(EventChoices, EventChoices.OM)
class Event(BookingBase):

    tags = None

    users = models.ManyToManyField(User, related_name="+", blank=True)
    description = models.TextField(default="", blank=True)
