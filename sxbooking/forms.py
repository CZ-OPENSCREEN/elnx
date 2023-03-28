import datetime
from dateutil.relativedelta import relativedelta, weekdays

from django import forms
from django.core.exceptions import PermissionDenied, ValidationError
from django.contrib.auth import get_user_model
from django.utils.functional import cached_property
from django.utils import timezone

from screenx.forms import ModelField  # , ModelMultipleField
from sxassay.models import Device, DeviceGroup

from .models import DeviceBooking
from .utils import permissions

User = get_user_model()


class HiddenInput(forms.HiddenInput):

    def value_from_datadict(self, data, files, name):
        return data.get(name).split(",")


def check_device_available(
    obj, tfrom, tto, exclude=None, group_check=True, return_query=False, user=None
):
    # print(obj)
    pclash = []
    fltr = {}
    if isinstance(obj, DeviceGroup):
        fltr["group"] = obj
        if group_check:  # booking group: check all devices in group
            # res = []
            for d in Device.objects.filter(group=obj):
                for name, time in check_device_available(
                    d, tfrom, tto, exclude, False, True, user
                ).values_list(
                    "device__name", "booked_from"
                ):
                    pclash.append((name, time, None))
    else:
        fltr["device"] = obj
        if group_check and obj.group:  # booking device: check also its group if any
            for name, time in check_device_available(
                obj.group, tfrom, tto, exclude, False, True, user
            ).values_list("group__name", "booked_from"):
                pclash.append((name, time, None))
            # gavail = self.check_device_available(obj.group, tfrom, tto, exclude, False, True)
            # if not gavail:
            #     return False
    q = DeviceBooking.objects.filter(
        booked_from__lt=tto, booked_to__gt=tfrom, rejected=False, **fltr
    )
    if exclude:
        q = q.exclude(**exclude)
    if return_query:
        return q
    c = 0
    for gn, gpk, bf, mail in q.values_list(
        "group__name", "group__pk", "booked_from", "user__email"
    ):
        # print(gn, gpk, mail)
        if isinstance(obj, DeviceGroup) and obj.pk == gpk:
            pclash.append(
                (
                    gn, bf, {
                        "email": mail,
                        "cname": obj.name,
                        "cfrom": tfrom,
                        "cuser": {
                            "name": " ".join([
                                getattr(user, a) for a in ["first_name", "last_name"]
                                if getattr(user, a)
                            ]),
                            "username": user.username,
                            "email": user.email,
                        }
                    }
                )
            )
        else:
            c += 1
    return c == 0, pclash


class DeviceBookingForm(forms.ModelForm):

    class Meta:
        model = DeviceBooking
        fields = [
            "label", "duration", "device", "group", "booked_from", "booked_to", "user",
            "experiment", "project", "type", "period", "repetitions", "room_restriction",
            "restriction_label",
        ]
        widgets = {
            "device": forms.HiddenInput,
            "group": forms.HiddenInput,
            "user": forms.HiddenInput,
        }

        field_classes = {
            "device": ModelField,
            "group": ModelField,
            "user": ModelField,
            "experiment": ModelField,
            "project": ModelField,
        }

    clash_approve = forms.BooleanField(required=False, initial=False, widget=forms.HiddenInput)

    def __init__(
        self, user=None, repeat="this", group_ids=None, timezone=None, *args, **kwargs
    ):
        self.user = user
        self.repeat = repeat
        super().__init__(*args, **kwargs)
        pf = self.fields["period"]
        self.group_ids = {int(gid) for gid in group_ids or []}
        pf.choices = filter(lambda ch: ch[0], pf.choices)
        pf.initial = "weekly"
        btype = self.fields["type"]
        btype2perm = {
            "booking": "book", "request": "request",
            "maintenance": "administrate", "failure": "administrate"
        }
        self.timezone = timezone
        if user:
            perms = permissions(user)
            btype.choices = filter(lambda x: perms[btype2perm[x[0]]], btype.choices)

    duration = forms.FloatField(
        label="Duration [hours]", initial=2, min_value=0.5, max_value=48, required=False
    )

    repeat = forms.BooleanField(initial=False, label="Repeat", required=False)

    # repeat_end = forms.DateTimeField(label="Repeat end", required=False)
    endless = forms.BooleanField(initial=False, label="Never", required=False)
    repetitions = forms.IntegerField(min_value=1, max_value=200, initial=5, required=False)

    user = ModelField(User.objects.all(), label="User", required=False)

    def clean_booked_from(self):
        bf = self.cleaned_data["booked_from"]
        if bf:
            bf = bf.astimezone(timezone.get_current_timezone())
        if not bf:
            raise ValidationError(self.fields["booked_from"].error_messages["required"])
        # self.booked_from_offest = bf.utcoffset() or datetime.timedelta()
        return bf

    def check_device_available(self, obj, tfrom, tto, exclude=None, group_check=True, user=None):
        avail, pclash = check_device_available(obj, tfrom, tto, exclude, group_check, user=user)
        self.passable_clash.extend(pclash)
        return avail

    # def check_device_available(
    #     self, obj, tfrom, tto, exclude=None, group_check=True, return_query=False
    # ):
    #     print(obj)
    #     fltr = {}
    #     if isinstance(obj, DeviceGroup):
    #         fltr["group"] = obj
    #         if group_check:  # booking group: check all devices in group
    #             # res = []
    #             for d in Device.objects.filter(group=obj):
    #                 for name, time in self.check_device_available(
    #                     d, tfrom, tto, exclude, False, True
    #                 ).values_list(
    #                     "device__name", "booked_from"
    #                 ):
    #                     self.passable_clash.append((name, time, None))
    #                 # res.append(
    #                 #     self.check_device_available(d, tfrom, tto, exclude, False, True)
    #                 # )
    #             # if not all(res):
    #             #     return False
    #     else:
    #         fltr["device"] = obj
    #         if group_check and obj.group:  # booking device: check also its group if any
    #             for name, time in self.check_device_available(
    #                 obj.group, tfrom, tto, exclude, False, True
    #             ).values_list("group__name", "booked_from"):
    #                 self.passable_clash.append((name, time, None))
    #             # gavail = self.check_device_available(obj.group, tfrom, tto, exclude, False, True)
    #             # if not gavail:
    #             #     return False
    #     q = DeviceBooking.objects.filter(
    #         booked_from__lt=tto, booked_to__gt=tfrom, rejected=False, **fltr
    #     )
    #     if exclude:
    #         q = q.exclude(**exclude)
    #     if return_query:
    #         return q
    #     c = 0
    #     for gn, gpk, bf, mail in q.values_list(
    #         "group__name", "group__pk", "booked_from", "user__email"
    #     ):
    #         print(gn, gpk, mail)
    #         if isinstance(obj, DeviceGroup) and obj.pk == gpk:
    #             self.passable_clash.append((gn, bf, mail))
    #         else:
    #             c += 1
    #     return c == 0

    def convert_period(self, dt):
        val = self.cleaned_data["period"]
        if val == "daily":
            return datetime.timedelta(days=1)
        elif val == "weekly":
            return datetime.timedelta(days=7)
        elif val == "eoweek":
            return datetime.timedelta(days=14)
        elif val == "monthly":
            return relativedelta(months=1)
        elif val == "monthly_ord":
            wd_ord = (dt.day - 1) // 7 + 1
            return relativedelta(months=1, day=1, weekday=weekdays[dt.weekday()](wd_ord))
        elif val == "monthly_last":
            return relativedelta(months=2, day=1, days=-1, weekday=weekdays[dt.weekday()](-1))
        elif val == "quarterly":
            return relativedelta(months=3)
        elif val == "semianually":
            return relativedelta(months=6)
        elif val == "yearly":
            return relativedelta(years=1)
        raise self.add_error(f"Invalid period value '{val}'")

    @cached_property
    def repeat_time_changed(self):
        i = self.orig_instance
        d = self.cleaned_data
        print(i.period, d["period"], i.repetitions, d["repetitions"])
        return not all([
            not (i.booked_from - self.cleaned_data["booked_from"]),
            not (i.booked_to - self.cleaned_data["booked_to"]),
            i.period == d["period"],
            i.repetitions == (1 if d["repetitions"] is None else d["repetitions"])
        ])

    @property
    def device_group(self):
        return self.cleaned_data.get("device") or self.cleaned_data.get("group")

    def repeat_clean(self):
        """Repeat specific clean method"""
        self.repetitions = []
        self.edit_repeat = None
        check_exclude = {}
        bf = self.cleaned_data["booked_from"]
        bt = self.cleaned_data["booked_to"]
        user = self.cleaned_data["user"]
        if self.instance.pk:
            #  no change in times or periodicity, we dont have to check
            if self.repeat_time_changed:
                to_del = DeviceBooking.objects.filter(
                    parent=self.orig_instance.parent,
                    booked_from__gt=bf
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

        reps = 1000 if self.cleaned_data["endless"] else self.cleaned_data["repetitions"]
        orig_bf = bf
        for x in range(reps - 1):
            period = self.convert_period(bf)
            utcoffset = bf.utcoffset()
            bf += period
            # re-set timezone because we might have crossed DST
            bf = bf.astimezone(self.timezone)
            bf += utcoffset - bf.utcoffset()
            bt = bf + self.duration_delta
            if self.check_device_available(self.device_group, bf, bt, check_exclude, user=user):
                self.repetitions.append((bf, bt))
            else:
                self.add_error("repetitions", "Clash with existing event")
            # 100 reps and 10 years is endless enough
            if x > 100 and bf - orig_bf > datetime.timedelta(days=365 * 10):
                break

    def clean_device(self):
        device = self.cleaned_data.get("device")
        if device:
            if device.group_id in self.group_ids:
                raise ValidationError("Device in group cannot be booked togehter with whole group")
        return device

    def clean(self):
        self.passable_clash = []
        self.clash_approval_needed = False
        d = self.cleaned_data
        user = d["user"]
        rtype = d["type"]
        if not self.device_group:
            self.add_error(
                "device", self.fields["device"].error_messages["required"]
            )
        perms = permissions(self.user)
        if rtype == 'book' and not perms["book"]:
            raise PermissionDenied()

        if rtype == 'request' and not perms["request"]:
            raise PermissionDenied()

        if self.instance.pk and self.instance.user != self.user and not perms["modify_others"]:
            raise PermissionDenied()

        self.orig_instance = self.instance

        try:
            duration = d.get("duration")
            booked_from = d["booked_from"]
            booked_to = None
            if duration:
                booked_to = booked_from + datetime.timedelta(hours=d["duration"])
            else:
                booked_to = d["booked_to"]
            if not booked_to:
                for f in ["duration", "booked_to"]:
                    self.add_error(f, self.fields[f].error_messages["required"])

            if booked_to <= booked_from:
                self.add_error("booked_to", "End time must be > than start time")
            d["booked_from"] = booked_from
            d["booked_to"] = booked_to
            self.duration_delta = booked_to - booked_from
        except Exception:
            pass

        proj = d.get("project")
        exp = d.get("experiment")
        label = d.get("label")

        DBT = DeviceBooking.BookingTypes

        booking_type = DBT.B
        bt = d["type"]
        if bt:
            bt = DBT(bt)
        else:
            bt = booking_type

        if bt not in (DBT.B, DBT.R) and not perms["administrate"]:
            raise PermissionDenied()

        if user != self.user and not perms["change_user"]:
            raise PermissionDenied()

        if bt in (booking_type, DBT.R) and not proj and not label:
            # self.add_error("project", self.fields["project"].error_messages["required"])
            # self.add_error("label", self.fields["label"].error_messages["required"])

            msg = "Project or Label fields is required"

            self.add_error("project", msg)
            self.add_error("label", msg)

        if d["repeat"]:
            if self.repeat == "all":
                if self.repeat_time_changed:
                    self.add_error(None, "Cannot change all when time is shifting")
                else:
                    self.instance = self.instance.parent
            if not d["period"]:
                self.add_error("period", self.fields["period"].error_messages["required"])

            # self.period_val = self.convert_period()
            # if d["repeat_end"] < d["booked_from"]:
            #     self.add_error("repeat_end", "End time must be > than start time")
        if exp and proj:
            if exp.project_id != proj.pk:
                if proj.project_parent_id is None or exp.project_id != proj.project_parent_id:
                    self.add_error("experiment", "Experiment doesn't belong to the project")

        if (self.instance.pk is None or self.repeat_time_changed) and self.device_group:
            # if bt is not DBT.F:
            #     avail, pclash = check_device_available(
            #         self.device_group, booked_from, booked_to, {"pk": self.instance.pk},
            #     )
            #     self.passable_clash.extend(pclash)
            #     if not avail:
            #         self.add_error("booked_from", "Device is not available for this time")
            if(
                bt is not DBT.F  # failure don't check for availabality
                and not self.check_device_available(
                    self.device_group, booked_from, booked_to, {"pk": self.instance.pk},
                    user=user
                )
            ):
                self.add_error("booked_from", "Device is not available for this time")

        if d.get("repeat") and not self.errors:
            self.repeat_clean()

        if self.passable_clash:
            if bt is DBT.R:  # requesting is OK
                pass
            elif bt is DBT.B:
                # user can approve himself
                if self.user.has_perm("sxbooking.approve_booking"):
                    # and already approved
                    if d.get("clash_approve"):
                        pass
                    else:  # ask for approval
                        self.clash_approval_needed = True
                else:
                    self.add_error("booked_from", "Device is not available for this time")

        if d.get("room_restriction") and not d.get("restriction_label"):
            self.add_error(
                "restriction_label",
                self.fields["restriction_label"].error_messages["required"]
            )

        d["user"] = d.get("user") or self.user

        if self.cleaned_data["endless"]:
            self.cleaned_data["repetitions"] = 0

    def save(self, *args, **kwargs):
        new = self.instance.pk is None
        obj = super().save(*args, **kwargs)
        self.repeat_objects = []
        if self.cleaned_data.get("repeat") and (new or self.repeat != "this"):
            if new or (self.repeat == "follow" and self.repeat_time_changed):
                obj.parent = obj
                obj.save()

            if self.edit_repeat:
                if self.edit_repeat["type"] == "replace":
                    self.edit_repeat["delete"].delete()
                elif self.edit_repeat["type"] == "edit":
                    DeviceBooking.objects.filter(
                        parent=self.instance.parent,
                        booked_from__gt=self.instance.booked_from
                    ).update(
                        **self.edit_repeat["changed_fields"]
                    )
                    return obj

            for bf, bt in self.repetitions:
                robj = DeviceBooking(parent=obj, booked_from=bf, booked_to=bt)
                for attr in [
                    "label", "device", "group", "user", "room_restriction", "restriction_label",
                    "experiment", "project", "type", "period", "repetitions"
                ]:
                    setattr(robj, attr, getattr(obj, attr))
                robj.save()
                self.repeat_objects.append(robj)
        return obj
