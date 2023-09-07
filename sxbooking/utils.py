import datetime
from collections import defaultdict
from dateutil.relativedelta import relativedelta

from django.utils import timezone
from django.db.models import Q

# from sxassay.models import Device  # , DeviceGroup


# def permissions(user, booking=None):
#     approve = False
#     if user.has_perm("sxbooking.approve_booking"):
#         approve = True
#     else:
#         if user.has_perm("sxbooking.approve_booking_device"):
#             if booking:
#                 device = booking.device
#                 if device.users.filter(pk=user.pk):
#                     approve = True
#                 elif device.parent and device.parent.users.filter(pk=user.pk):
#                     approve = True
#             approve = True

#     return {
#         "book": user.has_perm("sxbooking.create_booking"),
#         "request": user.has_perm("sxbooking.request_booking"),
#         "approve": approve,
#         "administrate": user.has_perm("sxbooking.administerate_booking"),
#         "modify_others": user.has_perm("sxbooking.modify_others_booking"),
#         "change_user": user.has_perm("sxbooking.change_booking_user"),
#         "user_id": user.pk,
#     }


# def get_devices():
#     res = []
#     # groups = {
#     #     pk: {
#     #         "label": name, "children": [], "id": f"group-{pk}",
#     #         "pk": pk, "expanded": True, "type": "group"
#     #     } for pk, name in DeviceGroup.objects.all().values_list("pk", "name")
#     # }
#     device_map = {}

#     for pk, name, label, location, parent_id in Device.objects.filter(
#         in_service=True
#     ).values_list("pk", "name", "label", "location__name", "parent_id").order_by(
#         "-parent_id"  # i.e. non-group members first
#     ):
#         device = {
#             "id": pk,
#             "pk": pk,
#             "label": f"{name} {label}",
#             "location": location,
#             "parent": parent_id if parent_id else None,
#         }
#         device_map[device["id"]] = device
#         if not parent_id:
#             res.append(device)
#         else:
#             pd = device_map[parent_id]
#             if "children" not in pd:
#                 pd["children"] = []
#             pd["children"].append(device)
#             # device["group"] = f"group-{group_id}"
#             # groups[group_id]["children"].append(device)

#     # res = [*filter(lambda g: len(g["children"]), groups.values()), *res]
#     return res


def month_booking_update_check(model, date, last_update):
    date_end = date + relativedelta(months=1)
    return model.objects.filter(
        Q(
            booked_from__lt=date_end + datetime.timedelta(days=10),
            booked_to__gt=date - datetime.timedelta(days=10),
        ) | Q(
            dbooked_from__lt=date_end + datetime.timedelta(days=10),
            dbooked_to__gt=date - datetime.timedelta(days=10),
        ),
        modified__gt=last_update
    ).count() > 0


def month_bookigs(model, date, resource_id_name, extra_fields=None, extra=None):
    date_end = date + relativedelta(months=1)
    ctz = timezone.get_current_timezone()

    bookings = (model.objects.filter(
        booked_from__lt=date_end + datetime.timedelta(days=10),
        booked_to__gt=date - datetime.timedelta(days=10),
        # rejected=False
    ) | model.objects.filter(
        dbooked_from__lt=date_end + datetime.timedelta(days=10),
        dbooked_to__gt=date - datetime.timedelta(days=10),
        # rejected=False
    ))
    res = defaultdict(lambda: defaultdict(list))
    for (
        uname, uid, bf, bt, rej, rr, dbf, dbt, label, rid,
        pk, btype, prd, rep, wd,
        ufname, usname, *extra_values
    ) in bookings.values_list(
        "user__username", "user__pk", "booked_from", "booked_to",
        "rejected", "rejected_reason",
        "dbooked_from", "dbooked_to", "label", resource_id_name,
        "pk", "type", "period", "repetitions", "whole_day",
        "user__first_name", "user__last_name", *(extra_fields or [])
    ):
        if wd:
            bf = dbf
            bt = dbt
        else:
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

        day_from = bf if wd else bf.date()
        repeat = bool(prd)
        date_base = bf + datetime.timedelta(0)
        if not wd:
            date_base = date_base.replace(
                hour=0, minute=0, second=0, microsecond=0
            )
        for dayspan in range(((bt if wd else bt.date()) - day_from).days + 1):
            span_base = date_base + datetime.timedelta(days=dayspan)
            # if resource is booked till midnight, don't show it in this day
            if not wd and (span_base - bt).total_seconds() == 0:
                continue
            # elimiate some very long out-of-scope bookings

            dc = date
            dec = date_end
            if wd:
                dc = dc.date()
                dec = dec.date()
            if (span_base - dc).days < -10 or (span_base - dec).days > 10:
                continue
            day = day_from + datetime.timedelta(days=dayspan)
            item = {
                "username": uname,
                "user": uid,
                "userLabel": user,
                "resource": rid,
                "date": bf.isoformat(),
                "end": bt.isoformat(),
                "duration": delta.total_seconds() / 3600,
                "type": btype,
                "label": label,
                "id": pk,
                "repeat": repeat,
                "endless": repeat and not rep,
                "period": prd,
                "repetitions": rep,
                "whole_day": wd,
                "rejected": rej,
                "rejected_reason": rr,
            }
            if extra_fields:
                if extra:
                    extra(item, extra_values)
                else:
                    for i, ef in enumerate(extra_fields):
                        item[ef] = extra_values[i]

            res[day.strftime("%Y-%m-%d")][rid].append(item)

    def sort_key(i):
        if i["whole_day"]:
            return datetime.datetime.combine(
                datetime.date.fromisoformat(i["date"]),
                datetime.time(0),
                date.tzinfo,
            )
        return datetime.datetime.fromisoformat(i["date"])

    for ress in res.values():
        for bookings in ress.values():
            bookings.sort(key=sort_key)
    return res
