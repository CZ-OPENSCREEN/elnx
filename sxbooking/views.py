import datetime
from collections import defaultdict
from dateutil.relativedelta import relativedelta
import json
import pytz

from django.conf import settings
from django.views.generic import View
from django.http import JsonResponse
from django.db.models import Q
from django.utils import timezone
from django.core.mail import send_mail
from django.utils.datastructures import MultiValueDict
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.template.loader import render_to_string

from screenx.base import ScreenxView
from sxassay.models import Device, DeviceGroup
from screenx.forms import ScreenxSerializer
from screenx import utils

from .models import DeviceBooking
from .forms import DeviceBookingForm
from .utils import permissions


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
        if BTS(booking.type) is BTS.R:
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
            # send_mail(
            #     f"ScreenX device booking: {'Approved' if type else 'Rejected'}",
            #     " ".join([
            #         f"Your reservation of {d} on",
            #         f"""{
            #             booking.booked_from.strftime(cls.dfmt)
            #         } - {
            #             booking.booked_to.strftime(cls.dfmt)
            #         }""",
            #         f"repeated {booking.repetitions}x {booking.period}"
            #         if booking.repetitions > 1 else "",
            #         f" was {'APPROVED' if type else 'REJECTED'}.",
            #     ]),
            #     "booking@screenx.cz",
            #     [booking.user.email]

            # )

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

    def get(self, req):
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

    def post(self, req):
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
                        self.send_mail(mails, obj, "booking_request")

        return JsonResponse({
            "status": True,
            "message": "Booking created",
        })
        # else:
        #     return JsonResponse({
        #         "form": ScreenxSerializer(form).get_result(),
        #         "status": False,
        #     })

    def put(self, req, booking_id):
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

    def delete(self, req, booking_id):
        try:
            body = req.body
            data = {}
            if body:
                data = json.loads(body)
            repeat = data.get("repeating", "this")
            obj = DeviceBooking.objects.get(pk=booking_id)
            if repeat == "this":
                # if deleting parent event of repeating event
                # we have to set new parent for rest of the events
                if obj.parent and obj.parent == obj:
                    new_parent = DeviceBooking.objects.filter(parent=obj.parent).exclude(
                        pk=obj.pk
                    ).order_by("booked_from")
                    if new_parent:
                        new_parent = new_parent[0]
                        DeviceBooking.objects.filter(parent=obj.parent).exclude(
                            pk=obj.pk
                        ).update(parent=new_parent)
                obj.delete()
            elif repeat == "follow":
                obj.delete()
                if obj.parent_id:

                    DeviceBooking.objects.filter(
                        parent_id=obj.parent_id, booked_from__gt=obj.booked_from
                    ).delete()

            elif repeat == "all":
                obj.parent.delete()

            return JsonResponse({
                "status": True,
                "message": "Booking deleted"
            })
        except DeviceBooking.DoesNotExist:
            return JsonResponse({
                "status": False,
                "message": f"Booking ID {booking_id} does not exist",
            })

    def patch(self, req, booking_id):
        booking = DeviceBooking.objects.get(pk=booking_id)
        data = json.loads(req.body)
        at = data.get("type") == "approve"
        self.approve(booking, at)

        return JsonResponse({
            "status": True,
            "message": f"Booking {'approved' if at else 'rejected'}",
        })
