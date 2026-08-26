import datetime
import abc
import logging
from dateutil.relativedelta import relativedelta, weekdays

from django import forms
from django.core.exceptions import PermissionDenied
from django.contrib.auth import get_user_model
from django.utils.functional import cached_property
from django.db.models import Q, ForeignKey

from screenx.forms import ModelMultipleField

# from screenx.forms import ModelField  # , ModelMultipleField
# from sxassay.models import Device  # , DeviceGroup

# from .models import DeviceBooking, BOOKING_TYPES
from .models import BOOKING_TYPES, BookingTypesBase

logger = logging.getLogger(__name__)

User = get_user_model()


def check_resource_available(
    model, resource, timezone, tfrom, tto, exclude=None, user=None, return_query=False,
    resource_name="resource"
):
    if not tto:
        return True
    if resource:
        if tfrom.__class__ is datetime.date:
            wd_tfrom = tfrom
            wd_tto = tto

            # transform date range to datetime range - mignight to mignight in current timezone
            tfrom = datetime.datetime.combine(tfrom, datetime.time(0))
            tfrom = timezone.localize(tfrom)
            tto = datetime.datetime.combine(tto, datetime.time(0))
            tto = timezone.localize(tto) + datetime.timedelta(days=1)
        else:
            # shift a microsecond so we can join time and whole-day events
            wd_tfrom = tfrom.replace(tzinfo=None) + datetime.timedelta(microseconds=1)
            wd_tto = tto.replace(tzinfo=None) - datetime.timedelta(microseconds=1)

        q = model.objects.filter(
            booked_from__lt=tto, booked_to__gt=tfrom, rejected=False,
            whole_day=False, **{resource_name: resource}
        ) | model.objects.filter(
            dbooked_from__lte=wd_tto, dbooked_to__gte=wd_tfrom,
            rejected=False, whole_day=True, **{resource_name: resource}
        )
        if exclude:
            q = q.exclude(**exclude)
        if return_query:
            return q
        return not q.count()
    return True


class BookingFormBase(forms.ModelForm):

    default_error_messages = {
        "not_available": "Resource is not available for this time"
    }

    error_messages = {}

    clash_approve = forms.BooleanField(required=False, initial=False, widget=forms.HiddenInput)

    def __init__(
        self, *args, user: User | None = None, repeat="this", timezone=None, **kwargs
    ):
        self.user = user
        self.repeat_mode = repeat
        self.timezone = timezone
        super().__init__(*args, **kwargs)
        error_messages = self.error_messages
        self.error_messages = {**self.default_error_messages, **error_messages}
        self.passable_clash = []
        self.not_passable_clash = []
        self.clash_approval_needed = False
        self.change_repeat_all = False
        self.duration_delta = None
        # self.repeat_time_changed = None
        self.repetitions = []
        self.edit_repeat = None
        self.repeat_objects = []
        self.repeat_changed_objects = []
        self.new = None
        pf = self.fields["period"]
        pf.choices = filter(lambda ch: ch[0], pf.choices)
        pf.initial = "weekly"
        btype = self.fields["type"]
        btype2perm = {
            "booking": "book", "request": "request",
            "maintenance": "administrate", "failure": "administrate"
        }

        repetitions = self.fields["repetitions"]
        repetitions.min_value = 1
        repetitions.max_value = 200
        repetitions.required = False
        if user:
            perms = self.get_permissions(user)

            btype.choices = filter(lambda x: perms[btype2perm[x[0].type]], btype.choices)
            btype.initial = btype.choices[0][0]
    duration = forms.FloatField(
        label="Duration [hours]", initial=2, min_value=0.5, max_value=48, required=False
    )

    repeat = forms.BooleanField(initial=False, label="Repeat", required=False)

    # repeat_end = forms.DateTimeField(label="Repeat end", required=False)
    endless = forms.BooleanField(initial=False, label="Never", required=False)

    def convert_period(self, dt, orig_dt):
        val = self.cleaned_data["period"]
        eomonth = 0
        weekday = weekdays[dt.weekday()]
        if val.startswith("eomonthly"):
            eomonth = 1
            val = val[2:]
        if val == "daily":
            return datetime.timedelta(days=1)
        elif val == "weekly":
            return datetime.timedelta(days=7)
        elif val == "eoweek":
            return datetime.timedelta(days=14)
        elif val == "monthly":
            return relativedelta(months=1 + eomonth)
        elif val == "monthly_ord":
            wd_ord = (dt.day - 1) // 7 + 1
            return relativedelta(months=1 + eomonth, day=1, weekday=weekday(wd_ord))
        elif val == "monthly_last":
            return relativedelta(
                months=2 + eomonth, day=1, days=-1, weekday=weekday(-1)
            )
        elif val == "quarterly":
            return relativedelta(months=3, day=orig_dt.day, weekday=weekday)
        elif val == "semianually":
            return relativedelta(months=6, day=orig_dt.day, weekday=weekday)
        elif val == "yearly":
            return relativedelta(years=1, day=orig_dt.day, weekday=weekday)
        raise self.add_error(f"Invalid period value '{val}'")

    @cached_property
    def repeat_time_changed(self):
        i = self.instance
        d = self.cleaned_data
        check_list = [i.whole_day == d["whole_day"]]
        for dt in ["from", "to"]:
            attr = f"{'d' if d['whole_day'] else ''}booked_{dt}"
            val = d.get(attr)
            if val is not None:
                check_list.append(
                    getattr(i, attr) == val
                )
        return not all(check_list)

    @cached_property
    def repeat_period_changed(self):
        i = self.instance
        d = self.cleaned_data
        check_list = [
            i.period == d.get("period"),
            i.repetitions == (1 if d.get("repetitions") is None else d.get("repetitions"))
        ]
        return not all(check_list)

    @cached_property
    def repeat_changed(self):
        return self.repeat_time_changed or self.repeat_period_changed

    @classmethod
    @abc.abstractmethod
    def get_permissions(cls, user) -> dict[str, bool]:
        raise NotImplementedError

    def check_resource_available(self, tfrom, tto, exclude=None, user=None, return_query=False):
        resource = self.cleaned_data.get("resource")
        return check_resource_available(
            self._meta.model, resource, self.timezone,
            tfrom, tto, exclude=exclude, user=user, return_query=return_query
        )

    def clean(self):
        # self.passable_clash = []
        # self.not_passable_clash = []
        # self.clash_approval_needed = False
        # self.change_repeat_all = False
        d = self.cleaned_data
        user = d["user"]

        perms = self.get_permissions(self.user)
        # self.orig_instance = self.instance

        try:
            duration = d.get("duration")
            wd = d.get("whole_day") or False
            booked_from = d["dbooked_from"] if wd else d["booked_from"]
            if not booked_from:
                self.add_error(
                    "booked_from", self.fields["booked_from"].error_messages["required"]
                )
            booked_to = None
            if duration:
                booked_to = booked_from + datetime.timedelta(hours=d["duration"])
            else:
                booked_to = d["dbooked_to"] if wd else d["booked_to"]
            if not booked_to:
                for f in ["duration", "booked_to"]:
                    self.add_error(f, self.fields[f].error_messages["required"])

            if getattr(booked_to, "__lt__" if wd else "__le__")(booked_from):
                self.add_error("booked_to", "End time must be > than start time")
            if wd:
                d["dbooked_from"] = booked_from
                d["dbooked_to"] = booked_to
            else:
                booked_from = booked_from.astimezone(self.timezone)
                booked_to = booked_to.astimezone(self.timezone)
                d["booked_from"] = booked_from
                d["booked_to"] = booked_to
            self.duration_delta = booked_to - booked_from
        except Exception:
            logger.warning("Booking form date parsing failed", exc_info=True)

        DBT: type[BookingTypesBase] = self._meta.model.BookingTypes
        type_field = self._meta.model._meta.get_field("type")
        booking_type: BookingTypesBase = type_field.default
        bt = d.get("type")
        if bt:
            bt = DBT(bt)
        else:
            bt = booking_type

        if (
            bt.type not in (BOOKING_TYPES['booking'], BOOKING_TYPES['request'])
            and not perms["administrate"]
        ):
            raise PermissionDenied()

        if self.instance and self.instance.pk:
            if self.instance.user != self.cleaned_data["user"] and not perms["change_user"]:
                raise PermissionDenied()
        else:
            if user != self.user and not perms["change_user"]:
                raise PermissionDenied()

        if d["repeat"]:
            if self.repeat_mode == "all":
                if self.repeat_time_changed:
                    self.add_error(None, "Cannot change all when time is shifting")
                else:
                    # self.instance = self.instance.parent
                    self.change_repeat_all = True
            if not d["period"]:
                self.add_error("period", self.fields["period"].error_messages["required"])

        if (self.instance.pk is None or self.repeat_time_changed):
            if (
                bt.type != BOOKING_TYPES["failure"]  # failure don't check for availability
                and not self.check_resource_available(
                    booked_from, booked_to, {"pk": self.instance.pk}, user
                )
            ):
                self.add_error("booked_from", self.error_messages["not_available"])

        if d.get("repeat") and not self.errors:
            self.repeat_clean()

        if self.passable_clash:
            # no booking or request in clashes e.g. indirect failures or maintenance
            # just warn user and let him / her make the booking
            nbr = True
            br_set = {BOOKING_TYPES["booking"], BOOKING_TYPES["request"]}
            for pc in self.passable_clash:
                if DBT(pc[2]).type in br_set:
                    nbr = False
                    break
            if bt.type == BOOKING_TYPES["request"]:  # requesting is OK
                pass
            elif bt.type == BOOKING_TYPES["booking"]:
                # user can approve himself
                if perms["approve"] or nbr:
                    # and already approved
                    if d.get("clash_approve"):
                        pass
                    else:  # ask for approval
                        self.clash_approval_needed = True
                else:
                    self.add_error("booked_from", self.error_messages["not_available"])

        d["user"] = d.get("user") or self.user

        if self.cleaned_data["endless"]:
            self.cleaned_data["repetitions"] = 0

    def repeat_clean(self):
        """Repeat specific clean method"""
        check_exclude = {}
        d = self.cleaned_data
        if d["whole_day"]:
            bf = d["dbooked_from"]
            bt = d["dbooked_to"]
        else:
            bf = d["booked_from"]
            bt = d["booked_to"]
        user = d["user"]
        del_replace = None
        if self.instance.pk:
            # if editing only one of repeating events
            if self.repeat_mode == "this":
                return
            #  no change in times or periodicity, we dont have to check
            if self.repeat_changed:
                if self.instance.parent:
                    to_del = self._meta.model.objects.filter(
                        Q(booked_from__gt=bf) | Q(dbooked_from__gt=bf),
                        parent=self.instance.parent,
                    ).order_by("booked_from", "dbooked_from")
                    check_exclude["pk__in"] = [o.pk for o in to_del]
                    self.edit_repeat = {
                        "type": "replace",
                        "delete": to_del
                    }
                    # onyly time changed -> just replace deleted events
                    if not self.repeat_period_changed:
                        del_replace = len(to_del)
            else:
                changed_fields = {}
                for f in ["user", "label"]:
                    if self.cleaned_data[f] != getattr(self.instance, f):
                        changed_fields[f] = self.cleaned_data[f]
                self.edit_repeat = {
                    "type": "edit",
                    "changed_fields": changed_fields,
                }
                return

        reps = 1000 if d["endless"] else d["repetitions"]
        orig_bf = bf
        wd = d["whole_day"]
        for x in range(del_replace if del_replace is not None else (reps - 1)):
            period = self.convert_period(bf, orig_bf)
            if not wd:
                utcoffset = bf.utcoffset()
                bf += period
                # re-set timezone because we might have crossed DST
                bf = bf.astimezone(self.timezone)
                bf += utcoffset - bf.utcoffset()
            else:
                bf += period
            bt = bf + self.duration_delta
            if self.check_resource_available(bf, bt, check_exclude, user):
                self.repetitions.append((bf, bt))
            # else:
            #     self.add_error("repetitions", "Clash with existing event")
            # 100 reps and 10 years is endless enough
            if x > 100 and bf - orig_bf > datetime.timedelta(days=365 * 10):
                break
        if self.not_passable_clash:
            npcl = len(self.not_passable_clash)
            self.add_error(
                "repetitions",
                f"Clash with existing event{f' ({npcl}x)' if npcl > 1 else ''}"
            )

    def save(self, *args, **kwargs):
        self.new = self.instance.pk is None
        # return self.instance
        obj = super().save(*args, **kwargs)
        # self.repeat_objects = []
        # self.repeat_changed_objects = []
        BookingCls = self._meta.model
        if self.cleaned_data.get("repeat") and (self.new or self.repeat_mode != "this"):
            m2ms = {}
            for m2m in BookingCls._meta.many_to_many:
                m2ms[m2m.name] = list(getattr(obj, m2m.name).all())
            if self.new or (self.repeat_mode == "follow" and self.repeat_time_changed):
                obj.parent = obj
                obj.save()

            if self.edit_repeat:
                if self.edit_repeat["type"] == "replace":
                    self.edit_repeat["delete"].delete()
                elif self.edit_repeat["type"] == "edit":
                    if self.change_repeat_all:
                        objs = BookingCls.objects.filter(parent=self.instance.parent).exclude(
                            pk=self.instance.pk
                        )
                    else:
                        ibf = self.instance.booked_from or self.instance.dbooked_from
                        objs = BookingCls.objects.filter(
                            Q(booked_from__gt=ibf) | Q(dbooked_from__gt=ibf),
                            parent=self.instance.parent,
                        )
                    self.repeat_changed_objects = list(objs)

                    objs.update(
                        **self.edit_repeat["changed_fields"]
                    )
                    return obj

            for bf, bt in self.repetitions:
                # tattrs = {}
                if self.cleaned_data["whole_day"]:
                    tattrs = {
                        "dbooked_from": bf,
                        "dbooked_to": bt,
                    }
                else:
                    tattrs = {
                        "booked_from": bf,
                        "booked_to": bt,
                    }
                robj = BookingCls(parent=obj, **tattrs)
                #  copy all attrs except those we just set and aux attrs that are not in model
                copy_attrs = (
                    set(self.fields.keys()) - set(
                        [
                            "parent", "booked_from", "booked_to", "dbooked_from", "dbooked_to",
                            "endless", "duration", "clash_approve", "repeat"
                        ]
                    )
                )
                for attr in copy_attrs:
                    if attr not in m2ms and hasattr(obj, attr):
                        setattr(robj, attr, getattr(obj, attr))
                robj.save()
                for attr, vals in m2ms.items():
                    if vals:
                        getattr(robj, attr).set(vals)
                self.repeat_objects.append(robj)
        return obj


def get_booking_export_form(
    BookingModel, resource_name, extra_fields=None,
    extra_exclude=None, field_order=None,
):
    exclude = {
        "booked_from", "booked_to", "dbooked_from", "dbooked_to", "whole_day", "label",
        "parent", "period", "repetitions", "rejected_by", "rejected_date",
        "rejected_reason", "modified", "id", *(extra_exclude or [])
    }
    base_fields = [
        f for f in ["user", resource_name, "rejected"]
        if f is not None and f not in exclude
    ]

    fcc = {}

    if extra_fields is None:
        extra_fields = []
        for field in BookingModel._meta.fields:
            fn = field.name
            if fn not in exclude and fn not in base_fields:
                extra_fields.append(fn)
                if isinstance(field, ForeignKey):
                    fcc[fn] = ModelMultipleField

    meta = type(
        "Meta",
        tuple(),
        {
            "model": BookingModel,
            "fields": [*base_fields, *(extra_fields or [])],
            "field_classes": {
                "user": ModelMultipleField,
                **({"resource_name": ModelMultipleField} if resource_name else {}),
                **fcc,
            },
        }
    )
    Form = type(
        "BookingExportForm",
        (forms.ModelForm, ),
        {
            "Meta": meta,
            "year": forms.IntegerField(),
            "_post_clean": lambda self: None,
            "field_order": field_order or [
                "year", "user", *([resource_name] if resource_name else []),
                "type", *(extra_fields or []), "rejected"
            ],
            "type": forms.MultipleChoiceField(
                label="Booking type",
                choices=BookingModel._meta.get_field("type").choices,
            )

        }
    )

    for f in Form.base_fields.values():
        f.required = False

    return Form
