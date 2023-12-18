import datetime

from django.contrib.auth.models import Permission
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.urls import path
from django.http import JsonResponse
from django.conf import settings

from sxbooking.views import BookingViewBase, BookingActionsBase, BookingSecurityBase
from sxbooking.models import BOOKING_TYPES

from .forms import PeopleBookingForm, get_permissions
from .models import PeopleBooking

User = get_user_model()


class PeopleBookingSecurity(BookingSecurityBase):

    model = PeopleBooking

    @classmethod
    def get_permissions(cls, user, booking):
        return get_permissions(user, booking)

    def check_approve(self, req, booking):
        return booking.resource == req.user

    def check_edit(self, req, booking):
        bt = self.model.BookingTypes(booking.type)
        user = req.user
        if bt.type == "request":
            return booking.resource == user or booking.user == user
        else:
            return booking.resource == booking.user == user

    def check_delete(self, req, booking, data):
        user = req.user
        if data.get("soft"):
            return booking.resource == user or booking.user == user
        return False


@PeopleBookingSecurity.decorate_actions
class PeopleBookingActions(BookingActionsBase):
    model = PeopleBooking
    form = PeopleBookingForm
    url_name = "people-booking"
    # resource_id_name = "user__pk"
    booking_extra_fields = ["note", "project__name", "project__short_name", "project__id"]

    @staticmethod
    def booking_extra(booking, values):
        note, pname, psname, pid = values
        booking.update({
            "project": pid,
            "note": note,
            "project_name": psname or pname,
        })

    def custom_filter(self, bookings):
        if getattr(settings, "PEOPLE_BOOKING_FILTER_USERGROUP", False):
            user = self.request.user
            return bookings.filter(user__user_groups__in=user.user_groups.all())


class PeopleBookingView(BookingViewBase):
    app = "people_booking"
    title = "People"
    form = PeopleBookingForm
    url_name = "people-booking"
    actions = PeopleBookingActions

    def init_data(self):
        ret = super().init_data()
        ret["bookSelf"] = self.request.user.has_perm("sxassay.view_all_projects")
        return ret

    @staticmethod
    def get_resources():
        res = []
        for pk, uname, fn, ln in User.objects.all().values_list(
            "pk", "username", "first_name", "last_name"
        ):
            n = [fn, ln]
            label = " ".join([x for x in n if x])
            res.append(
                {
                    "id": pk,
                    "label": label or uname,
                }
            )
        return res

    @classmethod
    def get_urls(cls):
        ret = super().get_urls()
        ret.append(
            path("people_prefilter", cls.prefilter_people, name="people-prefilter")
        )
        return ret

    @classmethod
    def prefilter_people(cls, req):
        # perm = "sxassay.view_all_projects"
        perm = Permission.objects.get_by_natural_key(
            "view_all_projects", "screenx", "project",
        )
        return JsonResponse({
            "result": list(set(User.objects.filter(
                Q(groups__permissions=perm) | Q(user_permissions=perm)
            ).values_list("pk", flat=True)))
        })
