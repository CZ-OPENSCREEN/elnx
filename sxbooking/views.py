import datetime
from collections import defaultdict
from dateutil.relativedelta import relativedelta
import json
import pytz

from django.conf import settings
from django.views.generic import View
from django.http import (
    JsonResponse, HttpResponseBadRequest, HttpResponseRedirect, HttpResponseNotAllowed,
    HttpResponseNotFound
)
from django.db.models import Q
from django.utils import timezone
from django.core.mail import send_mail
from django.core import signing
from django.utils.datastructures import MultiValueDict
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.template.loader import render_to_string
from django.contrib.messages import success, info
# from contrib.auth.decorators import user_passes_test

from screenx.base import ScreenxView
from sxassay.models import Device, DeviceGroup
from screenx.forms import ScreenxSerializer
from screenx import utils

from .models import DeviceBooking
from .forms import DeviceBookingForm
from .utils import permissions


User = get_user_model()


class BookingSecurity(object):
    def __init__(self, permissions=None):
        if isinstance(permissions, str):
            permissions = (permissions, )

        self.permissions = permissions
        # self.fn = function

    def __call__(self, fc):
        def ret(actions, req, **kwargs):
            user = req.user
            if self.permissions:
                if not req.user.has_perms(self.permissions):
                    return HttpResponseNotAllowed()
            bid = kwargs.get("booking_id")
            if bid:
                try:
                    booking = DeviceBooking.objects.get(pk=kwargs["booking_id"])
                    if all([
                        booking.user.pk != user.pk,
                        not user.has_perm("sxbooking:modify_others_booking")
                    ]):
                        return HttpResponseNotAllowed("Modify other user's booking is not allowed")
                    kwargs["booking"] = booking
                except DeviceBooking.DoesNotExist:
                    return HttPResponsenotFound()
                    # return JsonResponse({
                    #     "status": False,
                    #     "message": f"Booking {bid} does not exist"
                    # })
            return fc(actions, req, **kwargs)
        return ret
        

        # return self.fn(*args, **kwargs)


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
            "permissions": permissions(self.request.user)
        }

        day = self.request.GET.get("day")
        month = self.request.GET.get("month")
        if day:
            ret["initDay"] = day
        elif month:
            ret["initMonth"] = month
        return ret


def get_devices(req):
    res = []
    groups = {
        pk: {
            "label": name, "children": [], "id": f"group-{pk}",
            "pk": pk, "expanded": True, "type": "group"
        } for pk, name in DeviceGroup.objects.all().values_list("pk", "name")
    }

    for pk, name, label, group_id in Device.objects.filter(
        in_service=True
    ).values_list("pk", "name", "label", "group_id"):
        device = {
            "id": f"device-{pk}",
            "pk": pk,
            "label": f"{name} {label}",
            "type": "device",
        }
        if not group_id:
            res.append(device)
        else:
            device["group"] = f"group-{group_id}"
            groups[group_id]["children"].append(device)

    res = [*filter(lambda g: len(g["children"]), groups.values()), *res]

    return JsonResponse({
        "devices": res,
    })


class BookingActions(View):

    booking_admin_permission = "administerate_booking"
    dfmt = "%Y-%m-%d %H:%M"

    def day_bookings(self, day):
        ctz = timezone.get_current_timezone()
        date = datetime.datetime.fromisoformat(day).replace(tzinfo=ctz)

        date_end = date + datetime.timedelta(days=1)
        bookings = DeviceBooking.objects.filter(
            booked_from__lt=date_end, booked_to__gt=date, rejected=False
        )

        res = defaultdict(list)
        for (
            uname, uid, bf, bt, label, did, gid,
            pk, eid, pid, type, prd, rep
        ) in bookings.values_list(
            "user__username", "user__pk", "booked_from", "booked_to", "label", "device_id",
            "group_id", "pk", "experiment_id", "project_id", "type", "period", "repetitions"
        ):
            bf = bf.astimezone(ctz)
            bt = bt.astimezone(ctz)
            start_time = bf.time()
            delta = bt - bf

            res[f"device-{did}" if did else f"group-{gid}"].append({
                "username": uname,
                "userid": uid,
                "date": bf.date().isoformat(),
                "start": start_time.strftime("%H:%M"),
                "duration": delta.total_seconds() / 3600,
                "experiment": eid,
                "project": pid,
                "type": type,
                "label": label,
                "id": pk,
                "period": prd,
                "repetitions": rep,
            })
        return res

    def month_bookigs(self, month):
        ctz = timezone.get_current_timezone()
        date = datetime.datetime.fromisoformat(month).replace(
            tzinfo=ctz
        )
        sd = date.replace(day=1)
        ed = sd + relativedelta(months=1)
        sd -= datetime.timedelta(days=10)
        ed += datetime.timedelta(days=10)
        events = defaultdict(lambda: {
            "bookings": 0,
            "time": 0,
            "devices": set(),
            "failure": 0,
            "failure_details": [],
            "maintenance": 0,
            "maintenance_details": [],
            "requests": 0,
        })
        BTS = DeviceBooking.BookingTypes
        for evt in DeviceBooking.objects.filter(
            booked_from__lt=ed, booked_to__gt=sd, rejected=False,
        ).select_related("device", "group"):
            booked_from = evt.booked_from.astimezone(ctz)
            booked_to = evt.booked_to.astimezone(ctz)
            evt_day = booked_from.replace(hour=0, minute=0, second=0, microsecond=0)
            bt = BTS(evt.type)
            booked_name = evt.device.name if evt.device else evt.group.name
            while True:
                iso_day = evt_day.date().isoformat()
                next_day = evt_day + datetime.timedelta(days=1)
                if bt is bt.B:
                    events[iso_day]["bookings"] += 1
                    events[iso_day]["devices"].add(evt.device_id)
                    events[iso_day]["time"] += (
                        (
                            min(next_day, booked_to)
                            - max(booked_from, evt_day)
                        ).total_seconds() / (60 * 60)
                    )
                elif bt is BTS.F:
                    events[iso_day]["failure"] += 1
                    events[iso_day]["failure_details"].append(
                        f"{booked_name}{f' ({evt.label})' if evt.label else ''}"
                    )
                elif bt is BTS.M:
                    events[iso_day]["maintenance"] += 1
                    events[iso_day]["maintenance_details"].append(
                        f"{booked_name}{f' ({evt.label})' if evt.label else ''}"
                    )
                elif bt is BTS.R:
                    events[iso_day]["requests"] += 1

                evt_day = next_day
                if evt.booked_to <= next_day:
                    break
        for day, de in events.items():
            de["devices"] = list(de["devices"])
        return events

    def approve(self, booking, type):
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
            for obj in objs:
                if type:
                    obj.type = BTS.B
                else:
                    obj.rejected = True
                obj.save()
            # d = booking.device.name if booking.device else booking.group.name
            self.send_mail(
                [booking.user.email], booking, "booking_request_resolved",
                {"type": type}
            )
            return True
        return False

    def get_email_context(self, booking):
        req = self.request
        day = booking.booked_from.strftime("%Y-%m-%d")
        link = (
            f'{req.scheme}://{req.get_host()}'
            f'{reverse("booking:calendar")}?day={day}'
        )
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
            "group": booking.group,
            "booking_name": (booking.device or booking.group).name,
            "date": {
                "from": booking.booked_from,
                "to": booking.booked_to,
            },
            "booking": booking,
            "link": link,
            "html": False,
            "site_title": settings.SITE_TITLE,
            "user_name": uname,
        }

    def send_mail(self, to, booking, template_basename, extra_context=None):
        context = self.get_email_context(booking)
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

    @BookingSecurity(permissions="sxbooking:approve_booking")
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


    def get(self, req, key=None, *args, **kwargs):
        if key:
            try:
                val = signing.loads(key)
                return self.quick_request_resolve(req, **val)
                
            except Exception as e:
                raise
                return HttpResponseBadRequest("Invalid key value")

        day = req.GET.get("day")
        tz = req.GET.get("timezone")

        if tz:
            tz = pytz.timezone(tz)
            loc_dt = tz.localize(datetime.datetime.now())
            timezone.activate(loc_dt.tzinfo)
        res = []
        if day:
            res = self.day_bookings(day)
        else:
            month = req.GET.get("month")
            res = self.month_bookigs(month)

        return JsonResponse({"bookings": res})

    def get_booking_admins(self):
        perm = Permission.objects.get(codename=self.booking_admin_permission)
        return User.objects.filter(
            Q(groups__permissions=perm) | Q(user_permissions=perm)
        ).distinct()

    def post(self, req, *args, **kwargs):
        forms = []
        group_ids = []
        for t in ["group", "device"]:
            for i in req.POST.get(t).split(","):
                if i:
                    fd = MultiValueDict({**req.POST, "group": [""], "device": [""], **{t: [i]}})
                    attrs = {}
                    if t == "group":
                        group_ids.append(i)
                    else:
                        attrs["group_ids"] = group_ids
                    form = DeviceBookingForm(req.user, data=fd, **attrs)
                    if form.is_valid():
                        forms.append(form)
                    else:
                        return JsonResponse({
                            "form": ScreenxSerializer(form).get_result(),
                            "status": False,
                        })
        # form = DeviceBookingForm(req.user, data=req.POST)
        # if form.is_valid():
        if not forms:
            form = DeviceBookingForm(req.user, data=req.POST)
            form.is_valid()
            return JsonResponse({
                "form": ScreenxSerializer(form).get_result(),
                "status": False,
            })
        booking_admins = None
        for form in forms:

            obj = form.save()
            if obj.BookingTypes(obj.type) is obj.BookingTypes.R:
                if not booking_admins:
                    booking_admins = self.get_booking_admins()
                    mails = [a.email for a in booking_admins if a.email]
                    if mails:
                        def get_link(t):
                            key = signing.dumps({
                                "booking_id": obj.pk,
                                "type": t,
                            })
                            return (
                                f'{req.scheme}://{req.get_host()}'
                                f'{reverse("booking:actions", args=[key])}'
                            )
                        extra_context = {
                            "link_approve": get_link(True),
                            "link_reject": get_link(False),
                        }
                        self.send_mail(mails, obj, "booking_request", extra_context)

        return JsonResponse({
            "status": True,
            "message": "Booking created",
        })
        # else:
        #     return JsonResponse({
        #         "form": ScreenxSerializer(form).get_result(),
        #         "status": False,
        #     })

    @BookingSecurity()
    def put(self, req, booking_id, *args, **kwargs):
        data = utils.parse_request_data(req)
        form = None
        repeat = data.get("repeating", "this")
        try:
            instance = DeviceBooking.objects.get(pk=booking_id)
            form = DeviceBookingForm(req.user, repeat, data=data, instance=instance)
            if form.is_valid():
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

    @BookingSecurity()
    def delete(self, req, booking_id, booking, *args, **kwargs):
        try:
            body = req.body
            data = {}
            if body:
                data = json.loads(body)
            repeat = data.get("repeating", "this")
            # obj = DeviceBooking.objects.get(pk=booking_id)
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
                        ).update(parent=new_parent)
                booking.delete()
            elif repeat == "follow":
                booking.delete()
                if booking.parent_id:

                    DeviceBooking.objects.filter(
                        parent_id=booking.parent_id, booked_from__gt=booking.booked_from
                    ).delete()

            elif repeat == "all":
                booking.parent.delete()

            return JsonResponse({
                "status": True,
                "message": "Booking deleted"
            })
        except DeviceBooking.DoesNotExist:
            return JsonResponse({
                "status": False,
                "message": f"Booking ID {booking_id} does not exist",
            })

    # @user_passes_test(lambda user: user.has_perm("sxbooking:approve_booking"))
    @BookingSecurity(permissions="sxbooking:approve_booking")
    def patch(self, req, booking_id, booking, *args, **kwargs):
        # booking = DeviceBooking.objects.get(pk=booking_id)
        data = json.loads(req.body)
        at = data.get("type") == "approve"
        self.approve(booking, at)

        return JsonResponse({
            "status": True,
            "message": f"Booking {'approved' if at else 'rejected'}",
        })
