from collections import defaultdict
import datetime

from django.db.models import Q
from django.utils.timezone import get_current_timezone
from django.conf import settings

from screenx.celery import app
from screenx.models import UserToGroup, UserGroup

from . import models, utils


@app.task
def weekly_absence_notification():
    (sd, ed), (sdt, edt) = utils.this_week_bounds()
    tz = get_current_timezone()
    objs = list(models.Absence.objects.filter(
        (Q(booked_from__gte=sdt) | Q(dbooked_from__gte=sd)),
        (Q(booked_to__lt=edt) | Q(dbooked_to__lt=ed)),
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

    g2msgs = defaultdict(list)
    for o in objs:
        grps = [groups[gid] for gid in u2gs[o.resource.pk]]
        for grp in grps:
            if grp in clients:
                g2msgs[grp].append(utils.format_notification(o, tz=tz))
    for grp, msgs in g2msgs.items():
        if settings.ABSENCE_NOTIFICATION_MOCK:
            for msg in msgs:
                print(f"\t{msg}")
        else:
            client, channel = clients[grp]
            client.chat_postMessage(
                channel=channel,
                text="\n".join(msgs)
            )
