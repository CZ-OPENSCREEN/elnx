import datetime
from collections import defaultdict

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

    def get(self, req):
        day = req.GET.get("day")
        date = datetime.datetime.fromisoformat(day).replace(tzinfo=timezone.get_current_timezone())

        date_end = date + datetime.timedelta(days=1)
        bookings = DeviceBooking.objects.filter(
            booked_from__lt=date_end, booked_to__gte=date
        )

        res = defaultdict(list)
        for uname, uid, bf, bt, label, did, pk in bookings.values_list(
            "user__username", "user__pk", "booked_from", "booked_to",
            "label", "device__pk", "pk"
        ):
            start_time = bf.time()
            delta = bt - bf

            res[did].append({
                "username": uname,
                "userid": uid,
                "date": bf.date().isoformat(),
                "start": start_time.strftime("%H:%M"),
                "duration": delta.total_seconds() / 3600,
                "label": label,
                "id": pk,
            })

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
