from collections import defaultdict

from django.contrib.auth.models import Permission
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.urls import path
from django.http import JsonResponse
from django.conf import settings

from sxbooking.views import BookingViewBase, BookingActionsBase, BookingSecurityBase
from sxbooking.models import BOOKING_TYPES
from screenx.models import UserToGroup

from django_utils.middleware import get_current_user

from .forms import PeopleBookingForm, get_permissions
from .models import PeopleBooking, Subject

User = get_user_model()


class PeopleBookingSecurity(BookingSecurityBase):

    model = PeopleBooking

    @classmethod
    def get_permissions(cls, user, booking):
        return get_permissions(user, booking)

    def check_approve(self, req, booking):
        return booking.resource == req.user

    def check_edit(self, req, booking, data):
        bt = self.model.BookingTypes(booking.type)
        user = req.user
        if bt.type == "request":
            return user in (booking.resource, booking.user)
        else:
            return booking.resource == booking.user == user

    def check_delete(self, req, booking, data):
        user = req.user
        if data.get("soft"):
            return user in (booking.resource, booking.user)
        return False


@PeopleBookingSecurity.decorate_actions
class PeopleBookingActions(BookingActionsBase):
    model = PeopleBooking
    form = PeopleBookingForm
    url_name = "people-booking"
    # resource_id_name = "user__pk"
    booking_extra_fields = [
        "note", "project__name", "project__short_name", "project__id",
        "subject_id", "subject__label"
    ]
    notification_key = "user_booking_calendar"

    export_form_extra_exclude = ["note"]

    @staticmethod
    def booking_extra(booking, values):
        note, pname, psname, pid, sbj_id, sbj_lbl = values
        booking.update({
            "project": pid,
            "note": note,
            "project_name": psname or pname,
            "subject": sbj_id,
            "subject_label": sbj_lbl,
        })

    def custom_filter(self, bookings):
        if getattr(settings, "PEOPLE_BOOKING_FILTER_USERGROUP", False):
            user = self.request.user
            return bookings.filter(user__user_groups__in=user.user_groups.all()).distinct()
        return bookings

    def get_email_template(self, name, type, fmt=None):
        return f"people_booking/email/{name}_{type}{f'_{fmt}' if fmt else ''}.txt"

    def booking_added(self, type, forms, objects):
        if type.type == BOOKING_TYPES["request"]:
            for form in forms:
                obj = form.instance
                # booking_admins = self.get_booking_admins(obj.device)
                # mails = [a.email for a in booking_admins if a.email]
                # if mails:
                extra_context = {
                    "link_approve": self.quick_approve_link(obj),
                    "link_reject": self.quick_reject_link(obj),
                }
                self.send_mail(
                    [obj.resource], obj, "booking_request", extra_context,
                    (obj.user.email, )
                )

        # elif type.type == BOOKING_TYPES["booking"]:
        #     self.mail_clash_report(objects)
        # elif type.type == BOOKING_TYPES["failure"]:
        #     for obj in objects:
        #         p, clashes, npclash = check_device_available(
        #             obj.device, obj.booked_from, obj.booked_to,
        #             exclude={"pk": obj.pk},
        #             user=obj.user, pass_all=True
        #         )
        #         res = defaultdict(list)
        #         for name, fr, bt, notify in clashes:
        #             res[notify["email"]].append({
        #                 "name": name,
        #                 "from": fr,
        #                 "link": self.booking_link(fr),
        #             })
        #         for mail, data in res.items():
        #             self.send_mail(
        #                 [mail], None, "booking_failure_notice", {
        #                     "failure": obj,
        #                     "name": obj.device.name,
        #                     "details": data
        #                 }
        #             )


class PeopleBookingView(BookingViewBase):
    app = "people_booking"
    title = "People"
    form = PeopleBookingForm
    url_name = "people-booking"
    actions = PeopleBookingActions
    module = "peopleBooking"

    def init_data(self, *args, **kwargs):
        ret = super().init_data()
        ret["bookSelf"] = self.request.user.has_perm("sxassay.view_all_projects")
        ret["bookingColors"] = {
            label: color for label, color in Subject.objects.all().values_list("label", "color")
        }
        return ret

    @staticmethod
    def get_resources():
        res = []
        query = User.objects.all()
        user = get_current_user()
        if getattr(settings, "PEOPLE_BOOKING_FILTER_USERGROUP", False):
            query = query.filter(user_groups__in=user.user_groups.all())
        user2groups = defaultdict(list)
        for uid, gid in UserToGroup.objects.filter(
            usergroup__in=user.user_groups.all()
        ).values_list("user__pk", "usergroup__pk"):
            user2groups[uid].append(gid)
        for pk, uname, fn, ln in query.distinct().values_list(
            "pk", "username", "first_name", "last_name"
        ):

            n = [fn, ln]
            label = " ".join([x for x in n if x])
            res.append(
                {
                    "id": pk,
                    "label": label or uname,
                    "groups": user2groups[pk],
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

        if getattr(settings, "PEOPLE_BOOKING_FILTER_USERGROUP", False):
            if req.user.user_groups.all():
                q = User.objects.filter(
                    user_groups__in=req.user.user_groups.all()
                ).distinct().values_list("pk", flat=True)
            else:
                q = User.objects.none()
        else:
            # TODO is not clear what permission is the right one
            perm = "screenx.view_projects"
            perm = Permission.objects.get_by_natural_key(
                "view_all_projects", "screenx", "project",
            )
            q = set(User.objects.filter(
                Q(groups__permissions=perm) | Q(user_permissions=perm)
            ).values_list("pk", flat=True))
        return JsonResponse({
            "result": list(q)
        })
