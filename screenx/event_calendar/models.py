from django.db import models
from django.contrib.auth import get_user_model

from sxbooking.models import BookingBase, set_type_choices, BOOKING_TYPES, BookingChoice
from screenx.models import ScreenxModel, UserGroup
from screenx.html_sanitization import SANITIZER
# from sxassay.models import Location

User = get_user_model()


class EventChoices(BookingChoice, models.Choices):

    OM = "online-meeting", BOOKING_TYPES["booking"], 'green-10', "Online meeting"
    MT = "meeting", BOOKING_TYPES["booking"], 'blue-10', "Meeting"
    DL = "deadline", BOOKING_TYPES["booking"], 'red-8', "Deadline"
    CF = "conference", BOOKING_TYPES["booking"], 'purple-10', "Conference"
    SV = "site-visit", BOOKING_TYPES["booking"], 'amber-8', "Site visit"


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
    url = models.URLField(blank=True, max_length=512)

    def save(self, *args, **kwargs):
        self.description = SANITIZER.clean(self.description)
        super().save(*args, **kwargs)


class Reminder(ScreenxModel):

    class Units(models.TextChoices):
        M = "minutes", "minutes"
        H = "hours", "hours"
        D = "days", "days"

    tags = None

    event = models.ForeignKey(Event, on_delete=models.CASCADE)
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True)
    time = models.DateTimeField()
    amount = models.IntegerField()
    amount_time = models.CharField(max_length=8)
    unit = models.CharField(choices=Units.choices, default=Units.M)
    task = models.CharField(max_length=64, null=True, default=None)
