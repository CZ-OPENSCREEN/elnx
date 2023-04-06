import datetime
from collections import defaultdict
from dateutil.relativedelta import relativedelta

from django.utils import timezone
from django.http import HttpResponseForbidden, HttpResponseNotFound

from sxassay.models import Device  # , DeviceGroup

from .models import DeviceBooking


def permissions(user):
    return {
        "book": user.has_perm("sxbooking.create_booking"),
        "request": user.has_perm("sxbooking.request_booking"),
        "approve": (
            user.has_perm("sxbooking.approve_booking")
            or user.has_perm("sxbooking.approve_booking_device")
        ),
        "administrate": user.has_perm("sxbooking.administerate_booking"),
        "modify_others": user.has_perm("sxbooking.modify_others_booking"),
        "change_user": user.has_perm("sxbooking.change_booking_user"),
        "user_id": user.pk,
    }


class BookingSecurity(object):
    def __init__(self, permissions=None, edit=False, approve=False):
        if isinstance(permissions, str):
            permissions = (permissions, )

        self.permissions = permissions
        self.edit = edit
        self.approve = approve
        # self.fn = function

    def __call__(self, fc):
        def ret(actions, req, **kwargs):
            # user = req.user
            if self.permissions:
                print(req.user, self.permissions, req.user.has_perms(self.permissions))
                if not req.user.has_perms(self.permissions):
                    return HttpResponseForbidden()
            bid = kwargs.get("booking_id")
            if bid:
                try:
                    booking = DeviceBooking.objects.select_related().get(pk=kwargs["booking_id"])
                    kwargs["booking"] = booking
                    if self.edit:
                        if not self.check_edit(req, booking):
                            return HttpResponseForbidden()
                    elif self.approve:
                        if not self.check_approve(req, booking):
                            return HttpResponseForbidden()
                except DeviceBooking.DoesNotExist:
                    return HttpResponseNotFound()
            return fc(actions, req, **kwargs)
        return ret

    def check_edit(self, req, booking):
        user = req.user
        BTS = DeviceBooking.BookingTypes
        bt = BTS(booking.type)
        if bt in (BTS.M, BTS.F):
            return user.has_perm("sxbooking.administerate_booking")
        if booking.user != user and not user.has_perm("sxbooking.change_booking_user"):
            return False
        if user.has_perm("sxbooking.modify_others_booking"):
            return True
        if bt is BTS.B:
            if user.has_perm("sxbooking.create_booking"):
                return booking.user == user
        return False

    def check_approve(self, req, booking):
        user = req.user
        if user.has_perm("sxbooking.approve_booking"):
            return True
        device = booking.device
        if user.has_perm("sxbooking.approve_booking_device"):
            if device.users.filter(pk=user.pk):
                return True
            elif device.parent and device.parent.users.filter(pk=user.pk):
                return True
        return False


def check_create(req, booking):
    user = req.user
    BTS = DeviceBooking.BookingTypes
    bt = BTS(booking.type)
    if bt in (BTS.M, BTS.F):
        return user.has_perm("sxbooking.administerate_booking")
    #     return True
    if booking.user != user and not user.has_perm("sxbooking.change_booking_user"):
        return False
    if bt is BTS.B:
        return user.has_perm("sxbooking.create_booking")
    elif bt is BTS.R:
        return user.has_perm("sxbooking.request_booking")
    return False


def get_devices():
    res = []
    # groups = {
    #     pk: {
    #         "label": name, "children": [], "id": f"group-{pk}",
    #         "pk": pk, "expanded": True, "type": "group"
    #     } for pk, name in DeviceGroup.objects.all().values_list("pk", "name")
    # }
    device_map = {}

    for pk, name, label, location, parent_id in Device.objects.filter(
        in_service=True
    ).values_list("pk", "name", "label", "location__name", "parent_id").order_by(
        "-parent_id"  # i.e. non-group members first
    ):
        device = {
            "id": f"device-{pk}",
            "pk": pk,
            "label": f"{name} {label}",
            "type": "device",
            "location": location,
            "parent": f"device-{parent_id}" if parent_id else None,
        }
        device_map[device["id"]] = device
        if not parent_id:
            res.append(device)
        else:
            pd = device_map[f"device-{parent_id}"]
            if "children" not in pd:
                pd["children"] = []
            pd["children"].append(device)
            # device["group"] = f"group-{group_id}"
            # groups[group_id]["children"].append(device)

    # res = [*filter(lambda g: len(g["children"]), groups.values()), *res]
    return res


def month_booking_update_check(date, last_update):
    date_end = date + relativedelta(months=1)
    return DeviceBooking.objects.filter(
        booked_from__lt=date_end + datetime.timedelta(days=10),
        booked_to__gt=date - datetime.timedelta(days=10),
        rejected=False,
        modified__gt=last_update
    ).count() > 0


def month_bookigs(date, update=None):
    date_end = date + relativedelta(months=1)
    ctz = timezone.get_current_timezone()
    # date_end = date + datetime.timedelta(days=1)
    bookings = DeviceBooking.objects.filter(
        booked_from__lt=date_end + datetime.timedelta(days=10),
        booked_to__gt=date - datetime.timedelta(days=10),
        rejected=False
    ).order_by("booked_from")

    res = defaultdict(lambda: defaultdict(list))
    for (
        uname, uid, bf, bt, label, did,  # gid,
        pk, eid, pid, btype, prd, rep,
        ufname, usname, pname, psname,
        rr, rl
    ) in bookings.values_list(
        "user__username", "user__pk", "booked_from", "booked_to", "label", "device_id",
        # "group_id",
        "pk", "experiment_id", "project_id", "type", "period", "repetitions",
        "user__first_name", "user__last_name", "project__name", "project__short_name",
        "room_restriction", "restriction_label",
    ):
        bf = bf.astimezone(ctz)
        bt = bt.astimezone(ctz)
        # start_time = bf.time()
        delta = bt - bf

        user = None
        if usname:
            names = [usname]
            if ufname:
                names.insert(0, ufname)
            user = " ".join(names)

        day_from = bf.date()
        for dayspan in range((bt.date() - day_from).days + 1):
            day = day_from + datetime.timedelta(days=dayspan)
            # res[day.strftime("%Y-%m-%d")][f"device-{did}" if did else f"group-{gid}"].append({
            res[day.strftime("%Y-%m-%d")][f"device-{did}"].append({
                "username": uname,
                "userid": uid,
                "user": user,
                "project_name": psname or pname,
                "date": bf.isoformat(),
                # "start": start_time.strftime("%H:%M"),
                "duration": delta.total_seconds() / 3600,
                "experiment": eid,
                "project": pid,
                "type": btype,
                "label": label,
                "id": pk,
                "period": prd,
                "repetitions": rep,
                "room_restriction": rr,
                "restriction_label": rl,
            })
    return res
