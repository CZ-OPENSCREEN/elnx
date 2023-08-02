import datetime
import abc
from dateutil.relativedelta import relativedelta, weekdays

from django import forms
from django.core.exceptions import PermissionDenied
from django.contrib.auth import get_user_model
from django.utils.functional import cached_property
from django.db.models import Q

# from screenx.forms import ModelField  # , ModelMultipleField
# from sxassay.models import Device  # , DeviceGroup

# from .models import DeviceBooking, BOOKING_TYPES
from .models import BOOKING_TYPES
# from .utils import permissions

User = get_user_model()


# def check_device_available(
#     obj, tfrom, tto, exclude=None, user=None,
#     group_check=True, return_query=False, pass_all=False
# ):
#     pclash = []
#     if group_check:  # booking group: check all devices in group
#         for d in Device.objects.filter(parent=obj):
#             for name, time, bt, mail in check_device_available(
#                 d, tfrom, tto, exclude, user, False, True
#             ).values_list(
#                 "device__name", "booked_from", "type", "user__email"
#             ):
#                 notify = None
#                 if pass_all:
#                     notify = {"email": mail}
#                 pclash.append((name, time, bt, notify))
#     if group_check and obj.parent_id:  # booking device: check also its group if any
#         for name, time, bt, mail in check_device_available(
#             obj.parent, tfrom, tto, exclude, user, False, True
#         ).values_list("device__name", "booked_from", "type", "user__email"):
#             notify = None
#             if pass_all:
#                 notify = {"email": mail}
#             pclash.append((name, time, bt, notify))
#     q = DeviceBooking.objects.filter(
#         booked_from__lt=tto, booked_to__gt=tfrom, rejected=False, device=obj
#     )
#     if exclude:
#         q = q.exclude(**exclude)
#     if return_query:
#         return q
#     c = 0
#     npclash = []
#     for dn, bf, mail, bt in q.values_list(
#         "device__name", "booked_from", "user__email", "type"
#     ):
#         if pass_all or obj.sharable:
#             pclash.append(
#                 (
#                     dn, bf, bt, {
#                         "email": mail,
#                         "cname": obj.name,
#                         "cfrom": tfrom,
#                         "cuser": {
#                             "name": " ".join([
#                                 getattr(user, a) for a in ["first_name", "last_name"]
#                                 if getattr(user, a)
#                             ]),
#                             "username": user.username,
#                             "email": user.email,
#                         }
#                     }
#                 )
#             )
#         else:
#             npclash.append((dn, bf))
#             c += 1
#     return c == 0, pclash, npclash


class BookingFormBase(forms.ModelForm):

    default_error_messages = {
        "not_available": "Resource is not available for this time"
    }

    error_messages = {}

    clash_approve = forms.BooleanField(required=False, initial=False, widget=forms.HiddenInput)

    def __init__(
        self, *args, user=None, repeat="this", timezone=None, **kwargs
    ):
        self.user = user
        self.repeat = repeat
        self.timezone = timezone
        super().__init__(*args, **kwargs)
        error_messages = self.error_messages
        self.error_messages = {**self.default_error_messages, **error_messages}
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
        i = self.orig_instance
        d = self.cleaned_data
        check_list = [i.whole_day == d["whole_day"]]
        for dt in ["from", "to"]:
            attr = f"{'d' if d['whole_day'] else ''}booked_{dt}"
            check_list.append(
                getattr(i, attr) == d[attr]
            )
        check_list.extend([
            i.period == d.get("period"),
            i.repetitions == (1 if d.get("repetitions") is None else d.get("repetitions"))
        ])
        return not all(check_list)

    @classmethod
    @abc.abstractmethod
    def get_permissions(cls, user):
        pass

    def check_resource_available(self, tfrom, tto, exclude=None, user=None, return_query=False):
        resource = self.cleaned_data.get("resource")
        if resource:
            if tfrom.__class__ is datetime.date:
                wd_tfrom = tfrom
                wd_tto = tto

                # transform date range to datetime range - mignight to mignight in current timezone
                tfrom = datetime.datetime.combine(tfrom, datetime.time(0))
                tfrom = self.timezone.localize(tfrom)
                tto = datetime.datetime.combine(tto, datetime.time(0))
                tto = self.timezone.localize(tto) + datetime.timedelta(days=1)
            else:
                # shift a microsecond so we can join time and whole-day events
                wd_tfrom = tfrom.replace(tzinfo=None) + datetime.timedelta(microseconds=1)
                wd_tto = tto.replace(tzinfo=None) - datetime.timedelta(microseconds=1)

            q = self._meta.model.objects.filter(
                booked_from__lt=tto, booked_to__gt=tfrom, rejected=False,
                resource=resource, whole_day=False
            ) | self._meta.model.objects.filter(
                dbooked_from__lte=wd_tto, dbooked_to__gte=wd_tfrom,
                rejected=False, resource=resource, whole_day=True
            )
            if exclude:
                q = q.exclude(**exclude)
            if return_query:
                return q
            return not q.count()
        return True

    def clean(self):
        self.passable_clash = []
        self.not_passable_clash = []
        self.clash_approval_needed = False
        d = self.cleaned_data
        # self.booked_from_offest = bf.utcoffset() or datetime.timedelta()
        user = d["user"]
        rtype = d["type"]

        perms = self.get_permissions(self.user)
        if rtype == 'book' and not perms["book"]:
            raise PermissionDenied()

        if rtype == 'request' and not perms["request"]:
            raise PermissionDenied()

        if self.instance.pk and self.instance.user != self.user and not perms["modify_others"]:

            raise PermissionDenied()

        self.orig_instance = self.instance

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
            pass

        DBT = self._meta.model.BookingTypes
        type_field = self._meta.model._meta.get_field("type")
        booking_type = type_field.default
        bt = d["type"]
        if bt:
            bt = DBT(bt)
        else:
            bt = booking_type

        if(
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
            if self.repeat == "all":
                if self.repeat_time_changed:
                    self.add_error(None, "Cannot change all when time is shifting")
                else:
                    self.instance = self.instance.parent
            if not d["period"]:
                self.add_error("period", self.fields["period"].error_messages["required"])

        if (self.instance.pk is None or self.repeat_time_changed):
            if(
                bt.type != BOOKING_TYPES["failure"]  # failure don't check for availabality
                and not self.check_resource_available(
                    booked_from, booked_to, {"pk": self.instance.pk}, user
                )
            ):
                self.add_error("booked_from", self.error_messages["not_available"])

        if d.get("repeat") and not self.errors:
            self.repeat_clean()

        if self.passable_clash:
            # no booking or request in clashes e.g. indirect failures or maintanance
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
        self.repetitions = []
        self.edit_repeat = None
        check_exclude = {}
        d = self.cleaned_data
        if d["whole_day"]:
            bf = d["dbooked_from"]
            bt = d["dbooked_to"]
        else:
            bf = d["booked_from"]
            bt = d["booked_to"]
        user = d["user"]
        if self.instance.pk:
            #  no change in times or periodicity, we dont have to check
            if self.repeat_time_changed:
                to_del = self._meta.model.objects.filter(
                    Q(booked_from__gt=bf) | Q(dbooked_from__gt=bf),
                    parent=self.orig_instance.parent,
                )
                check_exclude["pk__in"] = [o.pk for o in to_del]
                self.edit_repeat = {
                    "type": "replace",
                    "delete": to_del
                }
            else:
                changed_fields = {}
                for f in ["user", "label"]:
                    if self.cleaned_data[f] != getattr(self.orig_instance, f):
                        changed_fields[f] = self.cleaned_data[f]
                self.edit_repeat = {
                    "type": "edit",
                    "changed_fields": changed_fields,
                }
                return

        reps = 1000 if d["endless"] else d["repetitions"]
        orig_bf = bf
        wd = d["whole_day"]
        for x in range(reps - 1):
            period = self.convert_period(bf, orig_bf)
            if not wd:
                utcoffset = bf.utcoffset()
            bf += period
            if not wd:
                # re-set timezone because we might have crossed DST
                bf = bf.astimezone(self.timezone)
                bf += utcoffset - bf.utcoffset()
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
        new = self.instance.pk is None
        # return self.instance
        obj = super().save(*args, **kwargs)
        self.repeat_objects = []
        BookingCls = self._meta.model
        if self.cleaned_data.get("repeat") and (new or self.repeat != "this"):
            if new or (self.repeat == "follow" and self.repeat_time_changed):
                obj.parent = obj
                obj.save()

            if self.edit_repeat:
                if self.edit_repeat["type"] == "replace":
                    self.edit_repeat["delete"].delete()
                elif self.edit_repeat["type"] == "edit":
                    ibf = self.instance.booked_from or self.instance.dbooked_from
                    BookingCls.objects.filter(
                        Q(booked_from__gt=ibf) | Q(dbooked_from__gt=ibf),
                        parent=self.instance.parent,
                    ).update(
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
                    setattr(robj, attr, getattr(obj, attr))
                robj.save()
                self.repeat_objects.append(robj)
        return obj


# class DeviceBookingForm(BookingFormBase):

#     error_messages = {
#         "not_available": "Device is not available for this time"
#     }

#     class Meta:
#         model = DeviceBooking
#         # fields = [
#         #     "label", "duration", "device",  # "group",
#         #     "booked_from", "booked_to", "user",
#         #     "experiment", "project", "type", "period", "repetitions", "room_restriction",
#         #     "restriction_label",
#         # ]
#         exclude = ["parent"]
#         widgets = {
#             "device": forms.HiddenInput,
#             # "group": forms.HiddenInput,
#             # "user": forms.HiddenInput,
#         }

#         field_classes = {
#             "device": ModelField,
#             # "group": ModelField,
#             "user": ModelField,
#             "experiment": ModelField,
#             "project": ModelField,
#         }

#     def check_resource_available(self, tfrom, tto, exclude=None, user=None):
#         avail, pclash, npclash = check_device_available(
#             self.device, tfrom, tto, exclude, user
#         )
#         self.passable_clash.extend(pclash)
#         self.not_passable_clash.extend(npclash)
#         return avail

#     @property
#     def device(self):
#         return self.cleaned_data.get("device")

#     @classmethod
#     def get_permissions(self, user):
#         return permissions(user)

#     def clean(self):
#         d = self.cleaned_data
#         if not self.device:
#             self.add_error(
#                 "device", self.fields["device"].error_messages["required"]
#             )
#         super().clean()

#         proj = d.get("project")
#         exp = d.get("experiment")
#         label = d.get("label")

#         DBT = self._meta.model.BookingTypes

#         booking_type = DBT.B
#         bt = d["type"]

#         if bt in (booking_type, DBT.R) and not proj and not label:
#             msg = "Project or Label fields is required"
#             self.add_error("project", msg)
#             self.add_error("label", msg)

#         if exp and proj:
#             if exp.project_id != proj.pk:
#                 if proj.project_parent_id is None or exp.project_id != proj.project_parent_id:
#                     self.add_error("experiment", "Experiment doesn't belong to the project")

#         if d.get("room_restriction") and not d.get("restriction_label"):
#             self.add_error(
#                 "restriction_label",
#                 self.fields["restriction_label"].error_messages["required"]
#             )
