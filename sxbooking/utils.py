import datetime
from collections import defaultdict
from dateutil.relativedelta import relativedelta

from django.utils import timezone
from django.db.models import Q
from django.urls import reverse

from screenx.utils import build_absolute_url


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


def get_url_name(name, namespace=None):
    if namespace:
        ns = namespace
        if isinstance(ns, list):
            ns = ":".join(ns)
        return f"{ns}:{name}"
    return name


def booking_link(req, day, url_name, url_namespace=None, booking=None):
    params = []
    if isinstance(day, datetime.date):
        day = day.strftime("%Y-%m-%d")
        params.append(f"day={day}")
    if booking:
        params.append(f"event={booking}")
    sparams = f"?{'&'.join(params)}" if params else ""
    if req is None:
        return f"""{build_absolute_url(
            f"{get_url_name(url_name, url_namespace)}-calendar"
        )}{sparams}"""
    return req.build_absolute_uri(
        f'''{reverse(
            f"{get_url_name(url_name, url_namespace)}-calendar"
        )}{sparams}'''
    )


def sort_bookings(ctz):
    def ret(i):
        if i["whole_day"]:
            return datetime.datetime.combine(
                datetime.date.fromisoformat(i["date"]),
                datetime.time(0),
                ctz,
            )
        return datetime.datetime.fromisoformat(i["date"])
    return ret


def get_bookings(
    model, date_from, date_to, resource_id_name,
    extra_fields=None, extra=None, custom_filter=None, margin=None
):
    ctz = timezone.get_current_timezone()
    margin = margin or datetime.timedelta(days=0)
    if date_from is not None and date_to is not None:
        bookings = (model.objects.filter(
            booked_from__lt=date_to + margin, booked_to__gt=date_from - margin
        ) | model.objects.filter(
            dbooked_from__lt=date_to + margin, dbooked_to__gt=date_from - margin
        ))
    else:
        bookings = model.objects.all()
    if custom_filter:
        bookings = custom_filter(bookings)
    res = defaultdict(lambda: defaultdict(list))
    for (
        uname, uid, bf, bt,
        rej, rr, rbu, rbn, rbs,
        dbf, dbt, label,
        pk, btype, prd, rep, wd,
        ufname, usname, *extra_values
    ) in bookings.values_list(
        "user__username", "user__pk", "booked_from", "booked_to",
        "rejected", "rejected_reason",
        "rejected_by__username", "rejected_by__first_name", "rejected_by__last_name",
        "dbooked_from", "dbooked_to", "label",
        "pk", "type", "period", "repetitions", "whole_day",
        "user__first_name", "user__last_name",
        *([resource_id_name] if resource_id_name else []),
        *(extra_fields or [])
    ):
        if resource_id_name:
            rid = extra_values.pop(0)
        else:
            rid = None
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
            # eliminate some very long out-of-scope bookings
            if date_from and date_to:
                dc = date_from
                dec = date_to
                if wd:
                    dc = dc.date()
                    dec = dec.date()
                if (span_base - dc).days < -10 or (span_base - dec).days > 10:
                    continue
            day = day_from + datetime.timedelta(days=dayspan)
            rejected_by = []
            if rbs:
                rejected_by.append(rbs)
                if rbn:
                    rejected_by.insert(0, rbn)
            else:
                rejected_by.append(rbu or "")
            item = {
                "username": uname,
                "user": uid,
                "userLabel": user or uname,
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
                "rejected_by": " ".join(rejected_by),
            }
            if extra_fields:
                if extra:
                    extra(item, extra_values)
                else:
                    for i, ef in enumerate(extra_fields):
                        item[ef] = extra_values[i]
            elif extra:
                extra(item, None)

            res[day.strftime("%Y-%m-%d")][rid].append(item)

    for ress in res.values():
        for bookings in ress.values():
            bookings.sort(key=sort_bookings(ctz))
    return res
