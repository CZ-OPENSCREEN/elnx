import datetime
from collections import defaultdict
from dateutil.relativedelta import relativedelta

from django.utils import timezone

from sxassay.models import Device  # , DeviceGroup

from .models import DeviceBooking


def permissions(user, booking=None):
    approve = False
    if user.has_perm("sxbooking.approve_booking"):
        approve = True
    else:
        if user.has_perm("sxbooking.approve_booking_device"):
            if booking:
                device = booking.device
                if device.users.filter(pk=user.pk):
                    approve = True
                elif device.parent and device.parent.users.filter(pk=user.pk):
                    approve = True
            approve = True

    return {
        "book": user.has_perm("sxbooking.create_booking"),
        "request": user.has_perm("sxbooking.request_booking"),
        "approve": approve,
        "administrate": user.has_perm("sxbooking.administerate_booking"),
        "modify_others": user.has_perm("sxbooking.modify_others_booking"),
        "change_user": user.has_perm("sxbooking.change_booking_user"),
        "user_id": user.pk,
    }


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
            "id": pk,
            "pk": pk,
            "label": f"{name} {label}",
            "location": location,
            "parent": parent_id if parent_id else None,
        }
        device_map[device["id"]] = device
        if not parent_id:
            res.append(device)
        else:
            pd = device_map[parent_id]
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
        pk, eid, ename, pid, btype, prd, rep,
        ufname, usname, pname, psname,
        rr, rl
    ) in bookings.values_list(
        "user__username", "user__pk", "booked_from", "booked_to", "label", "device_id",
        # "group_id",
        "pk", "experiment_id", "experiment__name", "project_id", "type", "period", "repetitions",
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
            repeat = bool(prd)
            res[day.strftime("%Y-%m-%d")][did].append({
                "username": uname,
                "user": uid,
                "userLabel": user,
                "device": did,
                "project_name": psname or pname,
                "date": bf.isoformat(),
                # "booked_from": bf.strftime("%Y-%m-%d %H:%M:%S"),
                # "booked_to": bt.strftime("%Y-%m-%d %H:%M:%S"),
                # "start": start_time.strftime("%H:%M"),
                "duration": delta.total_seconds() / 3600,
                "experiment": eid,
                "experiment_name": ename,
                "project": pid,
                "type": btype,
                "label": label,
                "id": pk,
                "repeat": repeat,
                "endless": repeat and not rep,
                "period": prd,
                "repetitions": rep,
                "room_restriction": rr,
                "restriction_label": rl,
            })
    return res
