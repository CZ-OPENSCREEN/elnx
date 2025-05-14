from collections import defaultdict
import datetime
from prettytable import PrettyTable

from django.db.models import Q
from django.utils.timezone import get_current_timezone
from django.conf import settings

from screenx.celery import app
from screenx.models import UserToGroup, UserGroup

from . import models, utils


def format_duration(booking, tz):
    if booking.whole_day:
        bf = booking.dbooked_from
        bt = booking.dbooked_to
        if bf == bt:
            return ""
        (_, sw, _) = bf.isocalendar()
        (_, ew, _) = bt.isocalendar()
        if sw == ew:
            return f"until {bt.strftime('%a')}"
        else:
            return f"until {bt.strftime('%Y-%m-%d')}"
    else:
        bf = booking.booked_from.astimezone(tz)
        bt = booking.booked_to.astimezone(tz)
        if bf.date() == bt.date():
            return f"{utils.format_time(bf)} - {utils.format_time(bt)}"
        (_, sw, _) = bf.isocalendar()
        (_, ew, _) = bt.isocalendar()
        if sw == ew:  # same week:
            fmt = "%a"
        else:
            fmt = "%Y-%m-%d"
        return (
            f"{utils.format_time(bf)} - {bt.strftime(fmt)} {utils.format_time(bt)}"
        )


@app.task
def weekly_absence_notification():
    (sd, ed), (sdt, edt) = utils.this_week_bounds()
    tz = get_current_timezone()
    objs = list(models.Absence.objects.filter(
        (Q(booked_from__gte=sdt) | Q(dbooked_from__gte=sd)),
        (Q(booked_from__lt=edt) | Q(dbooked_from__lt=ed)),
        rejected=False,
    ).order_by("dbooked_from", "booked_from"))
    objs.sort(
        key=lambda o: (
            o.dbooked_from or o.booked_from.date(),
            o.booked_from or datetime.datetime.combine(
                o.dbooked_from, datetime.time(), tzinfo=tz
            )
        )
    )
    uids = [obj.user_id for obj in objs]
    u2gs = defaultdict(list)
    gids = set()
    for uid, gid in UserToGroup.objects.filter(
        user_id__in=uids
    ).values_list("user_id", "usergroup_id"):
        gids.add(gid)
        u2gs[uid].append(gid)
    groups = {g.pk: g for g in UserGroup.objects.filter(pk__in=gids)}
    clients = utils.slack_clients(list(groups.values()))

    # g2msgs = defaultdict(list)
    g2objs = defaultdict(list)
    for o in objs:
        grps = [groups[gid] for gid in u2gs[o.resource.pk]]
        for grp in grps:
            if grp in clients:
                g2objs[grp].append(o)
                # g2msgs[grp].append(utils.format_notification(o, tz=tz))
    for grp, obj in g2objs.items():
        day = None
        table = PrettyTable()
        table.field_names = ["Day", "Name", "Duration", "Reason"]
        table.align = "l"
        table.border = False
        rows = []
        for obj in objs:
            start = obj.dbooked_from if obj.whole_day else obj.booked_from
            sd = start.day
            if day and sd != day:
                if rows:
                    table.add_rows(rows, divider=True)
                rows = []
            day = sd
            name = []
            u = obj.user
            if u.last_name:
                if u.first_name:
                    name.append(f"{u.first_name[0]}.")
                name.append(u.last_name)
            else:
                name.append(u.username)

            rows.append([
                start.strftime("%a") if len(rows) == 0 else "",
                " ".join(name),
                # utils.date_range(obj),
                format_duration(obj, tz),
                "{}{}".format(
                    obj.BookingTypes(obj.type).label,
                    "\n({})".format(obj.label) if obj.label else ""
                )
            ])
        if rows:
            table.add_rows(rows, divider=True)
        if settings.ABSENCE_NOTIFICATION_MOCK:
            print(table)
        else:
            client, channel = clients[grp]
            client.chat_postMessage(
                channel=channel,
                text=f"Weekly absence summary\n```{table}```"
            )
