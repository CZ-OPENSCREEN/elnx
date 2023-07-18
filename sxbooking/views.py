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

from .models import DeviceBooking
from .forms import DeviceBookingForm, check_device_available
from . import utils
from .base import BookingActionsBase, BookingViewBase, BookingSecurityBase

User = get_user_model()


class DeviceBookingActions(BookingActionsBase):
    model = DeviceBooking
    form = DeviceBookingForm
    url_name = "device"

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
                                f"{self.url_namespace}:{self.url_name}-calender"
                            )}?day={day}'''
                        ),
                        **notify
                    })
        for mail, data in clash_report.items():
            self.send_mail(
                [mail], None, "booking_clash_report", {"details": data}
            )


class DeviceBookingSecurity(BookingSecurityBase):

    model = DeviceBooking

    @classmethod
    def get_permissions(cls, user, booking):
        return utils.permissions(user, booking)


class DeviceBookingView(BookingViewBase):

    title = "Device booking"
    form = DeviceBookingForm
    url_name = "device"
    url_namespace = "booking"
    actions = DeviceBookingSecurity.decorate_actions(
        DeviceBookingActions
    )

    def get_resources(req):
        return JsonResponse({
            "resources": utils.get_devices(),
        })
