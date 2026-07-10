import logging
from collections import defaultdict
import datetime
from prettytable import PrettyTable

from django.db.models import Q
from django.utils.timezone import get_current_timezone
from django.conf import settings

from screenx.celery import app
from screenx.models import UserToGroup, UserGroup

from . import models, utils

logger = logging.getLogger(__name__)


def format_duration(booking, tz, week_start):
    sw = week_start.isocalendar().week
    if booking.whole_day:
        bf = booking.dbooked_from
        bt = booking.dbooked_to
        if bf == bt:
            return ""
        ew = bt.isocalendar().week
        if sw == ew:
            return f"until {bt.strftime('%a')}"
        else:
            ret = []
            if bf < week_start:
                ret.append(f"from  {bf.strftime('%Y-%m-%d')}")
            ret.append(f"until {bt.strftime('%Y-%m-%d')}")
            return "\n".join(ret)

    else:
        bf = booking.booked_from.astimezone(tz)
        bt = booking.booked_to.astimezone(tz)
        if bf.date() == bt.date():
            return f"{utils.format_time(bf)} - {utils.format_time(bt)}"
        ew = bt.isocalendar().week
        wfmt, ffmt = "%a", "%Y-%m-%d"
        if sw == ew:  # same week:
            fmt = wfmt
        else:
            fmt = ffmt

        to = f"{bt.strftime(fmt)} {utils.format_time(bt)}"
        ftime = f"{utils.format_time(bf)}"

        if bf.date() < week_start:
            fdate = bf.strftime(ffmt)
            return f"from  {fdate} {ftime}\nuntil {to}"
        else:
            return f"{ftime} - {to}"


class PostAbsence:
    def __init__(self, client, channel, tables):
        self.client = client
        self.channel = channel
        self.tables = tables
        self.buffer = []
        self.len = 0

    def post(self):
        self.buffer = ["Weekly absence summary", "```"]
        for b in self.buffer:
            self.len += len(b)
        # self.len = len(self.buffer)
        for table in self.tables:
            for line in table.splitlines():
                if len(self.buffer) == 0:
                    self.buffer.append("```")
                    self.len += 3
                self.len += len(line)
                self.buffer.append(line)
                if self.len >= 3200:
                    self.dump()
            # if tidx < len(self.tables) - 1:
            #     self.buffer.append("\n")
        self.dump()

    def dump(self):
        if len(self.buffer):
            self.buffer.append("```")
            if settings.ABSENCE_NOTIFICATION_MOCK:
                logger.info("\n".join(self.buffer))
            else:
                self.client.chat_postMessage(
                    channel=self.channel,
                    text="\n".join(self.buffer)
                )
            self.buffer = []
            self.len = 0


@app.task
def weekly_absence_notification():
    (sd, ed), (sdt, edt) = utils.this_week_bounds(2)
    sw_num = sd.isocalendar().week
    tz = get_current_timezone()
    objs = list(models.Absence.objects.filter(
        Q(
            booked_from__lt=ed,
            booked_to__gte=sd,
        ) | Q(
            dbooked_from__lt=edt,
            dbooked_to__gte=sdt,
        ),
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

    g2objs = defaultdict(list)
    for o in objs:
        grps = [groups[gid] for gid in u2gs[o.resource.pk]]
        for grp in grps:
            if grp in clients:
                g2objs[grp].append(o)

    def get_table(weeks, rows, week):
        res = []
        if weeks > 1:
            if week == sw_num:
                res.append("This week")
            elif week == sw_num + 1:
                res.append("Next week")
            else:
                res.append(f"Week #{week}")
        table = PrettyTable()
        table.field_names = ["Day", "Name", "Duration", "Reason"]
        table.align = "l"
        table.border = False
        table.add_rows(rows, divider=True)
        res.append(str(table))
        return "\n".join(res)

    res = []
    for grp, objs in g2objs.items():
        report = grp.get_settings("absence_slack_reporting")
        if report == "weekly":
            weeks = 1
        elif report == "2weeks":
            weeks = 2
        else:
            continue
        rows = []
        week = None
        struc = {}
        for w in range(weeks):
            sdw = (sd + datetime.timedelta(weeks=w)).isocalendar()
            struc[(sdw.year, sdw.week)] = defaultdict(list)
        str_keys = {
            k: {
                "idx": idx,
                "start": datetime.date.fromisocalendar(*k, 1)
            }
            for idx, k in enumerate(struc.keys())
        }
        str_list = [*struc.keys()]
        for obj in objs:
            start = obj.dbooked_from if obj.whole_day else obj.booked_from.date()
            end = obj.dbooked_to if obj.whole_day else obj.booked_to.date()
            # start_date = start.date() if isinstance(start, datetime.datetime) else start
            start_date = max(start, sd)
            ical = start_date.isocalendar()
            week_end = datetime.date.fromisocalendar(ical.year, ical.week, 7)
            str_key = (ical.year, ical.week)
            if str_key not in struc:
                continue
            struc[str_key][ical.weekday].append(obj)
            if end > week_end:
                for r in range(str_keys[str_key]["idx"] + 1, len(str_keys)):
                    w = str_list[r]
                    wstart = str_keys[w]["start"]
                    if end >= wstart:
                        struc[w][1].append(obj)
        for (y, w), week in struc.items():
            rows = []
            week_start = datetime.date.fromisocalendar(y, w, 1)
            for abss in week.values():
                for ai, obj in enumerate(abss):
                    start = obj.dbooked_from if obj.whole_day else obj.booked_from.date()
                    name = []
                    u = obj.user
                    if u.last_name:
                        if u.first_name:
                            name.append(f"{u.first_name[0]}.")
                        name.append(u.last_name)
                    else:
                        name.append(u.username)
                    start_date = max(start, sd)
                    rows.append([
                        start_date.strftime("%a") if ai == 0 else "",
                        " ".join(name),
                        format_duration(obj, tz, week_start),
                        "{}{}".format(
                            obj.BookingTypes(obj.type).label,
                            "\n({})".format(obj.label) if obj.label else ""
                        )
                    ])
            res.append(get_table(weeks, rows, w))

        client, channel = clients[grp]
        pa = PostAbsence(client, channel, res)
        pa.post()

