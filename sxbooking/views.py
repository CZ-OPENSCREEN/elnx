import datetime
from collections import defaultdict
from dateutil.relativedelta import relativedelta

from django.views.generic import View
from django.http import JsonResponse
# from django.db.models import Q
from django.utils import timezone

from screenx.base import ScreenxView
from sxassay.models import Device
from screenx.forms import ScreenxSerializer
from screenx import utils

from .models import DeviceBooking
from .forms import DeviceBookingForm


class BookingView(ScreenxView):

    title = "Device booking"
    bundle = "booking"

    def init_data(self):
        return {
            "bookingForm": ScreenxSerializer(DeviceBookingForm()).get_result()
        }


def get_devices(req):
    res = []
    for pk, name, label in Device.objects.all().values_list("pk", "name", "label"):
        res.append({
            "id": pk,
            "label": f"{name} {label}",
        })

    return JsonResponse({
        "devices": res,
    })


class BookingActions(View):

    def day_bookings(self, day):
        date = datetime.datetime.fromisoformat(day).replace(tzinfo=timezone.get_current_timezone())

        date_end = date + datetime.timedelta(days=1)
        bookings = DeviceBooking.objects.filter(
            booked_from__lt=date_end, booked_to__gt=date
        )

        res = defaultdict(list)
        for uname, uid, bf, bt, label, did, pk, eid, pid, type in bookings.values_list(
            "user__username", "user__pk", "booked_from", "booked_to",
            "label", "device__pk", "pk", "experiment_id", "project_id", "type"
        ):
            start_time = bf.time()
            delta = bt - bf

            res[did].append({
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
            })
        return res

    def month_bookigs(self, month):
        date = datetime.datetime.fromisoformat(month).replace(
            tzinfo=timezone.get_current_timezone()
        )
        sd = date.replace(day=1)
        ed = sd + relativedelta(months=1)
        sd -= datetime.timedelta(days=10)
        ed += datetime.timedelta(days=10)
        events = defaultdict(lambda: {
            "bookings": 0,
            "time": 0,
            "devices": set(),
        })
        for evt in DeviceBooking.objects.filter(
            booked_from__lt=ed, booked_to__gt=sd
        ):
            # esd = evt.booked_from.replace(hour=0, minute=0, second=0, microsecond=0)
            evt_day = evt.booked_from.replace(hour=0, minute=0, second=0, microsecond=0)
            while True:
                iso_day = evt_day.date().isoformat()
                events[iso_day]["bookings"] += 1
                events[iso_day]["devices"].add(evt.device_id)
                next_day = evt_day + datetime.timedelta(days=1)
                # day_end = datetime.datetime.combine(
                #     next_day, datetime.time()
                # )
                events[iso_day]["time"] += (
                    (
                        min(next_day, evt.booked_to)
                        - max(evt.booked_from, evt_day)
                    ).total_seconds() / (60 * 60)
                )

                evt_day = next_day
                if evt.booked_to <= next_day:
                    break
        for day, de in events.items():
            de["devices"] = list(de["devices"])
        return events

    def get(self, req):
        day = req.GET.get("day")
        res = []
        if day:
            res = self.day_bookings(day)
        else:
            month = req.GET.get("month")
            res = self.month_bookigs(month)

        return JsonResponse({"bookings": res})

    def post(self, req):
        form = DeviceBookingForm(req.user, req.POST)
        if form.is_valid():
            form.save()
            return JsonResponse({
                "status": True,
                "message": "Booking created",
            })
        else:
            return JsonResponse({
                "form": ScreenxSerializer(form).get_result(),
                "status": False,
            })

    def put(self, req, booking_id):
        data = utils.parse_request_data(req)
        form = None
        try:
            instance = DeviceBooking.objects.get(pk=booking_id)
            form = DeviceBookingForm(req.user, data, instance=instance)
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
            DeviceBooking.objects.get(pk=booking_id).delete()
            return JsonResponse({
                "status": True,
                "message": "Booking deleted"
            })
        except DeviceBooking.DoesNotExist:
            return JsonResponse({
                "status": False,
                "message": f"Booking ID {booking_id} does not exist",
            })
