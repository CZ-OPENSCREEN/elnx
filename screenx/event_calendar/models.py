from django.db import models
from django.contrib.auth import get_user_model

from sxbooking.models import BookingBase, set_type_choices, BOOKING_TYPES, BookingChoice
from screenx.models import ScreenxModel, UserGroup
# from sxassay.models import Location

User = get_user_model()


class EventChoices(BookingChoice, models.Choices):

    OM = "online-meeting", BOOKING_TYPES["booking"], 'green-10', "Online meeting"
    MT = "meeting", BOOKING_TYPES["booking"], 'blue-10', "Meeting"


@set_type_choices(EventChoices, EventChoices.OM)
class Event(BookingBase):

    class Meta:
        permissions = [
            ("modify_others_events", "Can change events of others"),
        ]

    tags = None

    users = models.ManyToManyField(User, related_name="+", blank=True)
    groups = models.ManyToManyField(UserGroup, related_name="+", blank=True)
    description = models.TextField(default="", blank=True)
    room = models.ForeignKey("screenx.Location", on_delete=models.CASCADE, blank=True, null=True)


class Reminder(ScreenxModel):

    class Units(models.TextChoices):
        M = "minutes", "minutes"
        H = "hours", "hours"
        D = "days", "days"

    tags = None

    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True)
    time = models.DateTimeField()
    ammount = models.IntegerField()
    ammount_time = models.CharField(max_length=8)
    unit = models.CharField(choices=Units.choices, default=Units.M)
    task = models.CharField(max_length=64, null=True, default=None)
