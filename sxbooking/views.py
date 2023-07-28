from collections import defaultdict

from django.http import JsonResponse
from django.conf import settings
from django.db.models import Q
from django.core.mail import send_mail
from django.utils.safestring import mark_safe
from django.urls import reverse
from django.contrib.auth.models import Permission
from django.template.loader import render_to_string
from django.contrib.auth import get_user_model
from django.utils.datastructures import MultiValueDict
from django.core import signing

from sxassay.models import Device
from screenx.forms import ScreenxSerializer

from .models import DeviceBooking, BOOKING_TYPES
from .forms import DeviceBookingForm, check_device_available
from . import utils
from .base import BookingActionsBase, BookingViewBase, BookingSecurityBase

User = get_user_model()


class DeviceBookingSecurity(BookingSecurityBase):

    model = DeviceBooking

    @classmethod
    def get_permissions(cls, user, booking):
        return utils.permissions(user, booking)


@DeviceBookingSecurity.decorate_actions
class DeviceBookingActions(BookingActionsBase):
    model = DeviceBooking
    form = DeviceBookingForm
    url_name = "device"

    resource_id_name = "device_id"
    resource_name = "device"  # form field name
    booking_extra_fields = [
        "experiment_id", "experiment__name", "project_id", "project__name",
        "project__short_name", "room_restriction", "restriction_label"
    ]

    @staticmethod
    def booking_extra(booking, values):
        booking["device"] = booking["resource"]
        eid, ename, pid, pname, psname, rres, rres_label = values
        booking.update({
            "project_name": psname or pname,
            "experiment": eid,
            "experiment_name": ename,
            "project": pid,
            "room_restriction": rres,
            "restriction_label": rres_label,
        })

    def get_email_context(self, booking):
        req = self.request
        day = booking.booked_from.strftime("%Y-%m-%d")
        link = req.build_absolute_uri(
            reverse(f"{self.url_namespace}:{self.url_name}-calendar")
        )
        link = mark_safe(f"{link}?day={day}")
        link_event = mark_safe(f"{link}&event={booking.pk}")
        user = booking.user
        uname = user.username
        if user.last_name:
            names = [user.last_name]
            if user.first_name:
                names.insert(0, user.first_name)
            uname = " ".join(names)

        return {
            "user": user,
            "device": booking.device,
            # "group": booking.group,
            # "booking_name": (booking.device or booking.group).name,
            "date": {
                "from": booking.booked_from,
                "to": booking.booked_to,
            },
            "booking": booking,
            "link": link,
            "link_event": link_event,
            "html": False,
            "site_title": settings.SITE_TITLE,
            "user_name": uname,
        }

    def send_mail(self, to, booking, template_basename, extra_context=None):
        context = self.get_email_context(booking) if booking else {}
        if extra_context:
            context.update(extra_context)

        subject = message = render_to_string(
            template_name=f"email/{template_basename}_subject.txt",
            context=context,
            request=self.request,
        )

        message = render_to_string(
            template_name=f"email/{template_basename}_body.txt",
            context=context,
            request=self.request,
        )

        message_html = render_to_string(
            template_name=f"email/{template_basename}_body.txt",
            context={**context, "html": True},
            request=self.request,
        )

        send_mail(
            subject, message,
            "booking@screenx.cz", to, html_message=message_html
        )

    def get_booking_admins(self, device):
        eusers = [
            u for u in device.users.all()
            if u.has_perm("sxbooking.approve_booking_device")
        ]
        if not eusers and device.parent:
            eusers = [
                u for u in device.parent.users.all()
                if u.has_perm("sxbooking.approve_booking_device")
            ]
        if eusers:
            return eusers
        perm = Permission.objects.get(codename=self.booking_admin_permission)
        admins = set(User.objects.filter(
            Q(groups__permissions=perm) | Q(user_permissions=perm)
        ).distinct())
        return admins

    def mail_clash_report(self, bookings):
        clash_report = defaultdict(list)
        for obj in bookings:
            avail, pclash, npclash = check_device_available(
                obj.device, obj.booked_from, obj.booked_to,
                {"pk": obj.pk}, user=obj.user
            )
            for name, bf, bt, notify in pclash:
                if notify:
                    day = bf.strftime("%Y-%m-%d")
                    clash_report[notify["email"]].append({
                        "name": name,
                        "from": bf,
                        "type": bt,
                        "booking_url": self.request.build_absolute_uri(
                            f'''{reverse(
                                f"{self.url_namespace}:{self.url_name}-calendar"
                            )}?day={day}'''
                        ),
                        **notify
                    })
        for mail, data in clash_report.items():
            self.send_mail(
                [mail], None, "booking_clash_report", {"details": data}
            )

    def post(self, req, *args, **kwargs):
        dids = req.POST.get("device").split(",")
        ids, parent_ids = set(), set()
        for did, pdid in Device.objects.filter(pk__in=dids).values_list("pk", "parent_id"):
            ids.add(did)
            if pdid is not None:
                parent_ids.add(pdid)
        if ids & parent_ids:
            data = MultiValueDict({**req.POST, "device": [list(ids)[0]]})
            form = self.form(req.user, data=data)
            form.is_valid()
            form.add_error("device", "Device in group cannot be booked togehter with whole group")
            return JsonResponse({
                "status": False,
                "form": ScreenxSerializer(form).get_result(),
            })
        return super().post(req, *args, **kwargs)

    def booking_approved(self, booking, objects):
        self.send_mail(
            [booking.user.email], booking, "booking_request_resolved",
            {"type": True}
        )
        self.mail_clash_report(objects)

    def booking_rejected(self, booking, objects, reason):
        self.send_mail(
            [booking.user.email], booking, "booking_request_resolved",
            {"type": False, "reason": reason}
        )

    def booking_added(self, type, forms, objects):
        BTS = DeviceBooking.BookingTypes
        if type.type == BOOKING_TYPES["request"]:
            for form in forms:
                # if not booking_admins:
                obj = form.instance
                booking_admins = self.get_booking_admins(obj.device)
                mails = [a.email for a in booking_admins if a.email]
                if mails:
                    def get_link(t):
                        key = signing.dumps({
                            "booking_id": obj.pk,
                            "type": t,
                        })
                        return self.request.build_absolute_uri(
                            reverse(f"{self.url_namespace}:{self.url_name}-actions", args=[key])
                        )
                    extra_context = {
                        "link_approve": get_link(True),
                        "link_reject": get_link(False),
                        "clash": form.passable_clash,
                    }
                    self.send_mail(mails, obj, "booking_request", extra_context)

        elif type.type == BOOKING_TYPES["booking"]:
            self.mail_clash_report(objects)
        elif type.type == BOOKING_TYPES["failure"]:
            for obj in objects:
                p, clashes, npclash = check_device_available(
                    obj.device, obj.booked_from, obj.booked_to,
                    exclude={"pk": obj.pk},
                    user=obj.user, pass_all=True
                )
                res = defaultdict(list)
                for name, fr, bt, notify in clashes:
                    day = fr.strftime("%Y-%m-%d")
                    res[notify["email"]].append({
                        "name": name,
                        "from": fr,
                        "link": self.request.build_absolute_uri(
                            f'''{reverse(
                                f"{self.url_namespace}:{self.url_name}-calendar"
                            )}?day={day}'''
                        ),
                    })
                for mail, data in res.items():
                    self.send_mail(
                        [mail], None, "booking_failure_notice", {
                            "failure": obj,
                            "name": obj.device.name,
                            "details": data
                        }
                    )


class DeviceBookingView(BookingViewBase):

    title = "Device booking"
    form = DeviceBookingForm
    url_name = "device"
    url_namespace = "booking"
    actions = DeviceBookingActions

    @staticmethod
    def get_resources():
        return utils.get_devices()
