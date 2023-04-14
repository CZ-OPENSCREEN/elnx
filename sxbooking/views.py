import datetime
import json
import pytz
from dateutil.relativedelta import relativedelta
from collections import defaultdict
from dateutil.parser import isoparse

from django.conf import settings
from django.views.generic import View
from django.http import (
    JsonResponse, HttpResponseBadRequest, HttpResponseRedirect,
    HttpResponseForbidden
)
from django.db.models import Q
from django.utils import timezone
from django.core.mail import send_mail
from django.core import signing
from django.utils.datastructures import MultiValueDict
from django.utils.safestring import mark_safe
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.template.loader import render_to_string
from django.contrib.messages import success, info
# from contrib.auth.decorators import user_passes_test

from screenx.base import ScreenxView

from screenx.forms import ScreenxSerializer
from screenx.utils import parse_request_data
from sxassay.models import Device

from .models import DeviceBooking
from .forms import DeviceBookingForm, check_device_available
from . import utils


User = get_user_model()


class BookingView(ScreenxView):

    title = "Device booking"
    app = "booking"

    def init_data(self):
        ret = {
            **super().init_data(),
            "bookingForm": ScreenxSerializer(
                DeviceBookingForm(
                    self.request.user,
                    initial={
                        "user": self.request.user.pk,
                        "period": "weekly",
                    }
                )
            ).get_result(),
            "permissions": utils.permissions(self.request.user)
        }

        day = self.request.GET.get("day")
        event = self.request.GET.get("event")
        # month = self.request.GET.get("month")
        if day:
            ret["initDay"] = day
        if event:
            ret["initEvent"] = event
        # elif month:
        #     ret["initMonth"] = month
        return ret


def get_devices(req):
    return JsonResponse({
        "devices": utils.get_devices(),
    })


def user_bookings(req, month):
    res = []
    fr = None
    # m = req.GET.get("month")
    if month:
        try:
            fr = datetime.datetime.fromisoformat(month)
        except Exception:
            pass
    if fr is None:
        fr = datetime.datetime.now()
    fr = fr.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    to = fr + relativedelta(months=1)
    tz = pytz.timezone(req.GET["timezone"])

    for db in DeviceBooking.objects.filter(
        user=req.user,
        booked_from__lt=tz.localize(to),
        booked_to__gt=tz.localize(fr),
    ).select_related().order_by("-booked_from"):
        res.append(db.as_json(True, False))

    return JsonResponse({"bookings": res})


class BookingActions(View):

    booking_admin_permission = "approve_booking"
    dfmt = "%Y-%m-%d %H:%M"

    def mail_clash_report(self, bookings):
        clash_report = defaultdict(list)
        for obj in bookings:
            avail, pclash = check_device_available(
                obj.device or obj.group, obj.booked_from, obj.booked_to,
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
                            f'{reverse("booking:calendar")}?day={day}'
                        ),
                        **notify
                    })
        for mail, data in clash_report.items():
            self.send_mail(
                [mail], None, "booking_clash_report", {"details": data}
            )

    def approve(self, booking, type, reason=None):
        BTS = DeviceBooking.BookingTypes
        objs = []
        if BTS(booking.type) is BTS.R and not booking.rejected:
            parent = None
            if booking.parent:
                parent = booking.parent
            else:
                parent = booking
            objs.append(parent)
            objs.extend(DeviceBooking.objects.filter(parent=parent))
            self.mail_clash_report(objs)

            for obj in objs:
                if type:
                    obj.type = BTS.B
                else:
                    obj.rejected = True
                    if reason:
                        obj.rejected_reason = reason
                obj.save()
            # d = booking.device.name if booking.device else booking.group.name
            self.send_mail(
                [booking.user.email], booking, "booking_request_resolved",
                {"type": type, "reason": reason}
            )
            return True
        return False

    def get_email_context(self, booking):
        req = self.request
        day = booking.booked_from.strftime("%Y-%m-%d")
        link = req.build_absolute_uri(
            reverse("booking:calendar")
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

    @utils.BookingSecurity(approve=True)
    def quick_request_resolve(self, req, *, booking_id, type, booking):
        res = self.approve(booking, type)
        day = booking.booked_from.strftime("%Y-%m-%d")
        if res:
            success(req, f"Booking {'Approved' if type else 'Rejected'}")
        else:
            info(req, "Booking status was not changed. (already resolved?)")
        return HttpResponseRedirect(
            f'{reverse("booking:calendar")}?day={day}'
        )

    def set_tz(self, tz):
        self.timezone = pytz.timezone(tz)
        loc_dt = self.timezone.localize(datetime.datetime.now())
        timezone.activate(loc_dt.tzinfo)

    def get(self, req, key=None, *args, **kwargs):
        if key:
            try:
                val = signing.loads(key)
                return self.quick_request_resolve(req, **val)

            except Exception:
                return HttpResponseBadRequest("Invalid key value")

        # day = req.GET.get("day")
        tz = req.GET.get("timezone")
        if tz:
            self.set_tz(tz)

        res = []
        # if day:
        #     res = utils.day_bookings(day)
        # else:
        try:
            month = req.GET.get("month")
            ctz = timezone.get_current_timezone()
            date = datetime.datetime.fromisoformat(month).replace(tzinfo=ctz, day=1)

            last_update = req.GET.get("update")
            if last_update:
                last_update = isoparse(last_update)
                if not utils.month_booking_update_check(date, last_update):
                    return JsonResponse({"bookings": None})

            res = utils.month_bookigs(date)
        except Exception as e:
            return HttpResponseBadRequest(str(e))

        return JsonResponse({
            "bookings": res,
            "date": timezone.now().isoformat(),
        })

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

    def post(self, req, *args, **kwargs):
        forms = []
        # group_ids = []
        # device_ids = []
        tz = req.POST.get("timezone")
        if tz:
            self.set_tz(tz)

        clash_approve_needed = False
        passable_clashes = []
        # for t in ["group", "device"]:
        device_ids = set()
        device_parents = set()
        for i in req.POST.get("device").split(","):
            if i:
                fd = MultiValueDict({**req.POST, "device": [i]})
                # device_ids.add(i)
                # attrs = {}
                # if t == "group":
                #     group_ids.append(i)
                # else:
                #     attrs["group_ids"] = group_ids
                parent_child_error = False
                did, pdid = Device.objects.values_list("pk", "parent_id").get(pk=i)
                # parent_child_error = did in device_ids or pdid in device_ids
                parent_child_error = pdid in device_ids or did in device_parents
                device_ids.add(did)
                if pdid:
                    device_parents.add(pdid)

                form = DeviceBookingForm(
                    req.user, data=fd, timezone=self.timezone,
                    parent_child_error=parent_child_error
                )
                if form.is_valid():
                    # device = form.device
                    # devices.append(device.pk)
                    # if device.parent_id:
                    #     parents.add(device.parent_id)
                    passable_clashes.extend(form.passable_clash)
                    forms.append(form)
                    clash_approve_needed = clash_approve_needed or form.clash_approval_needed
                    if not utils.check_create(req, form.instance):
                        return HttpResponseForbidden()
                else:
                    return JsonResponse({
                        "form": ScreenxSerializer(form).get_result(),
                        "status": False,
                    })
        if clash_approve_needed:
            return JsonResponse({
                "form": ScreenxSerializer(form).get_result(),
                "status": False,
                "passable_clashes": passable_clashes,
                "clash_approve_needed": clash_approve_needed,
            })

        if not forms:
            form = DeviceBookingForm(req.user, data=req.POST, timezone=self.timezone)
            form.is_valid()
            return JsonResponse({
                "form": ScreenxSerializer(form).get_result(),
                "status": False,
            })
        # booking_admins = None
        all_objs = []
        bt = None
        for form in forms:

            obj = form.save()
            bt = obj.BookingTypes(obj.type)
            if bt is obj.BookingTypes.R:
                # if not booking_admins:
                booking_admins = self.get_booking_admins(obj.device)
                mails = [a.email for a in booking_admins if a.email]
                if mails:
                    def get_link(t):
                        key = signing.dumps({
                            "booking_id": obj.pk,
                            "type": t,
                        })
                        return req.build_absolute_uri(
                            reverse("booking:actions", args=[key])
                        )
                    extra_context = {
                        "link_approve": get_link(True),
                        "link_reject": get_link(False),
                        "clash": form.passable_clash,
                    }
                    self.send_mail(mails, obj, "booking_request", extra_context)
            all_objs.append(obj)
            all_objs.extend(form.repeat_objects)
        if bt is DeviceBooking.BookingTypes.B:
            self.mail_clash_report(all_objs)
        elif bt is DeviceBooking.BookingTypes.F:
            for obj in all_objs:
                p, clashes = check_device_available(
                    obj.device or obj.group, obj.booked_from, obj.booked_to,
                    exclude={"pk": obj.pk},
                    user=obj.user, pass_all=True
                )
                res = defaultdict(list)
                for name, fr, bt, notify in clashes:
                    day = fr.strftime("%Y-%m-%d")
                    res[notify["email"]].append({
                        "name": name,
                        "from": fr,
                        "link": req.build_absolute_uri(
                            f'{reverse("booking:calendar")}?day={day}'
                        ),
                    })
                for mail, data in res.items():
                    self.send_mail(
                        [mail], None, "booking_failure_notice", {
                            "failure": obj,
                            "name": (obj.group or obj.device).name,
                            "details": data
                        }
                    )

        return JsonResponse({
            "status": True,
            "message": "Booking created",
        })

    @utils.BookingSecurity(edit=True)
    def put(self, req, booking_id, *args, **kwargs):
        data = parse_request_data(req)
        form = None
        repeat = data.get("repeating", "this")
        tz = data.get("timezone")
        if tz:
            self.set_tz(tz)
        try:
            instance = DeviceBooking.objects.get(pk=booking_id)
            form = DeviceBookingForm(
                req.user, repeat, data=data, instance=instance, timezone=self.timezone
            )
            if form.is_valid():
                clash_approve_needed = form.clash_approval_needed
                if clash_approve_needed:
                    return JsonResponse({
                        "form": ScreenxSerializer(form).get_result(),
                        "status": False,
                        "passable_clashes": form.passable_clash,
                        "clash_approve_needed": clash_approve_needed,
                    })
                form.save()
                return JsonResponse({
                    "status": True,
                    "message": "Booking modified",
                })
            else:
                return JsonResponse({
                    "status": False,
                    "form": ScreenxSerializer(form).get_result()
                })
        except DeviceBooking.DoesNotExist:
            return JsonResponse({
                "status": False,
                "message": f"Boking ID ${booking_id} does not exist"
            })

    @utils.BookingSecurity(edit=True)
    def delete(self, req, booking_id, booking, *args, **kwargs):
        body = req.body
        data = {}
        if body:
            data = json.loads(body)
        repeat = data.get("repeating", "this")
        # obj = DeviceBooking.objects.get(pk=booking_id)
        created_field = DeviceBooking._meta.get_field("modified")
        created_field.auto_now = False
        now = timezone.now()
        if repeat == "this":
            # if deleting parent event of repeating event
            # we have to set new parent for rest of the events
            if booking.parent and booking.parent == booking:
                new_parent = DeviceBooking.objects.filter(parent=booking.parent).exclude(
                    pk=booking.pk
                ).order_by("booked_from")
                if new_parent:
                    new_parent = new_parent[0]
                    DeviceBooking.objects.filter(parent=booking.parent).exclude(
                        pk=booking.pk
                    ).update(parent=new_parent, modified=now)
            # booking.delete()
            booking.rejected = True
            booking.modified = now
            booking.save()
        elif repeat == "follow":
            # booking.delete()
            booking.rejected = True
            booking.modified = now
            booking.save()
            if booking.parent_id:

                # DeviceBooking.objects.filter(
                #     parent_id=booking.parent_id, booked_from__gt=booking.booked_from
                # ).delete()
                DeviceBooking.objects.filter(
                    parent_id=booking.parent_id, booked_from__gt=booking.booked_from
                ).update(rejected=True, modified=now)

        elif repeat == "all":
            # booking.parent.delete()
            if booking.parent_id:
                DeviceBooking.objects.filter(parent_id=booking.parent_id).update(
                    rejected=True, modified=now
                )
            else:
                booking.rejected = True
                booking.modified = now
                booking.save()
        created_field.auto_now = True
        return JsonResponse({
            "status": True,
            "message": "Booking deleted"
        })

    @utils.BookingSecurity(approve=True)
    def patch(self, req, booking_id, booking, *args, **kwargs):
        # booking = DeviceBooking.objects.get(pk=booking_id)
        data = json.loads(req.body)
        at = data.get("type") == "approve"
        self.approve(booking, at, data.get("reason"))

        return JsonResponse({
            "status": True,
            "message": f"Booking {'approved' if at else 'rejected'}",
        })
