import datetime
import json
import pytz
from dateutil.relativedelta import relativedelta
from collections import defaultdict
from dateutil.parser import isoparse
import abc

from django.views.generic import View
from django.http import (
    JsonResponse, HttpResponseBadRequest, HttpResponseRedirect,
    HttpResponseForbidden, HttpResponseNotFound
)
from django.utils import timezone
from django.core import signing
from django.utils.datastructures import MultiValueDict
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.messages import success, info
from django_utils.urls import path
# from contrib.auth.decorators import user_passes_test

from screenx.base import ScreenxView

from screenx.forms import ScreenxSerializer
from screenx.utils import parse_request_data
from sxassay.models import Device

from .models import DeviceBooking
from .forms import DeviceBookingForm, check_device_available
from . import utils

User = get_user_model()


class BookingViewBase(ScreenxView):

    app = "booking"

    @property
    @abc.abstractmethod
    def url_name(self):
        return

    @property
    @abc.abstractmethod
    def url_namespace(self):
        return

    @property
    @abc.abstractmethod
    def form(self):
        return

    @property
    @abc.abstractmethod
    def actions(self):
        return

    @abc.abstractmethod
    def get_resources(self):
        return

    def init_data(self):
        ret = {
            **super().init_data(),
            "bookingForm": ScreenxSerializer(
                self.form(
                    self.request.user,
                    initial={
                        "user": self.request.user.pk,
                        "period": "weekly",
                    }
                )
            ).get_result(),
            "permissions": self.form.get_permissions(self.request.user),
            "urlName": f"{self.url_namespace}:{self.url_name}",
        }

        day = self.request.GET.get("day")
        event = self.request.GET.get("event")
        # month = self.request.GET.get("month")
        if day:
            ret["initDay"] = day
        if event:
            ret["initEvent"] = event
        # elif month:
        #     ret["initMonth"] = month
        return ret

    def user_bookings(req, month):
        res = []
        fr = None
        # m = req.GET.get("month")
        if month:
            try:
                fr = datetime.datetime.fromisoformat(month)
            except Exception:
                pass
        if fr is None:
            fr = datetime.datetime.now()
        fr = fr.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        to = fr + relativedelta(months=1)
        tz = pytz.timezone(req.GET["timezone"])

        for db in DeviceBooking.objects.filter(
            user=req.user,
            booked_from__lt=tz.localize(to),
            booked_to__gt=tz.localize(fr),
        ).select_related().order_by("-booked_from"):
            res.append(db.as_json(True, False))

        return JsonResponse({"bookings": res})

    @classmethod
    def get_urls(cls):
        return [
            path(
                "", cls.as_view(), perm="sxbooking.view_devicebooking",
                name=f"{cls.url_name}-calendar"
            ),
            path("resources", cls.get_resources, name=f"{cls.url_name}-resources"),
            path("actions", cls.actions.as_view(), name=f"{cls.url_name}-actions"),
            path(
                "actions/<int:booking_id>", cls.actions.as_view(),
                name=f"{cls.url_name}-actions"
            ),
            path("actions/<str:key>", cls.actions.as_view(), name=f"{cls.url_name}-actions"),
            path(
                "user_bookings/<str:month>", cls.user_bookings,
                name=f"{cls.url_name}-user-bookings"
            ),
        ]


class BookingActionsBase(View):

    # booking_admin_permission = "approve_booking"
    # dfmt = "%Y-%m-%d %H:%M"

    @property
    @abc.abstractmethod
    def form(self):
        pass

    @property
    @abc.abstractmethod
    def model(self):
        pass

    @property
    @abc.abstractmethod
    def url_name(self):
        pass

    url_namespace = "booking"

    def approve(self, booking, type, reason=None):
        BTS = self.model.BookingTypes
        objs = []
        if BTS(booking.type) is BTS.R and not booking.rejected:
            parent = None
            if booking.parent:
                parent = booking.parent
            else:
                parent = booking
            objs.append(parent)
            objs.extend(self.model.objects.filter(parent=parent))
            self.mail_clash_report(objs)

            for obj in objs:
                if type:
                    obj.type = BTS.B
                else:
                    obj.rejected = True
                    if reason:
                        obj.rejected_reason = reason
                obj.save()
            self.send_mail(
                [booking.user.email], booking, "booking_request_resolved",
                {"type": type, "reason": reason}
            )
            return True
        return False

    # @utils.BookingSecurity(approve=True)
    def quick_request_resolve(self, req, *, booking_id, type, booking):
        res = self.approve(booking, type)
        day = booking.booked_from.strftime("%Y-%m-%d")
        if res:
            success(req, f"Booking {'Approved' if type else 'Rejected'}")
        else:
            info(req, "Booking status was not changed. (already resolved?)")
        return HttpResponseRedirect(
            f'{reverse(f"{self.url_namespace}:{self.url_name}-calendar")}?day={day}'
        )

    def set_tz(self, tz):
        self.timezone = pytz.timezone(tz)
        loc_dt = self.timezone.localize(datetime.datetime.now())
        timezone.activate(loc_dt.tzinfo)

    def get(self, req, key=None, *args, **kwargs):
        if key:
            try:
                val = signing.loads(key)
                return self.quick_request_resolve(req, **val)

            except Exception:
                return HttpResponseBadRequest("Invalid key value")

        # day = req.GET.get("day")
        tz = req.GET.get("timezone")
        if tz:
            self.set_tz(tz)

        res = []
        # if day:
        #     res = utils.day_bookings(day)
        # else:
        try:
            month = req.GET.get("month")
            ctz = timezone.get_current_timezone()
            date = datetime.datetime.fromisoformat(month).replace(tzinfo=ctz, day=1)

            last_update = req.GET.get("update")
            if last_update:
                last_update = isoparse(last_update)
                if not utils.month_booking_update_check(date, last_update):
                    return JsonResponse({"bookings": None})

            res = utils.month_bookigs(date)
        except Exception as e:
            return HttpResponseBadRequest(str(e))

        return JsonResponse({
            "bookings": res,
            "date": timezone.now().isoformat(),
        })

    def post(self, req, *args, **kwargs):
        forms = []
        tz = req.POST.get("timezone")
        if tz:
            self.set_tz(tz)

        clash_approve_needed = False
        passable_clashes = []
        device_ids = set()
        device_parents = set()
        for i in req.POST.get("device").split(","):
            if i:
                fd = MultiValueDict({**req.POST, "device": [i]})
                parent_child_error = False
                did, pdid = Device.objects.values_list("pk", "parent_id").get(pk=i)
                parent_child_error = pdid in device_ids or did in device_parents
                device_ids.add(did)
                if pdid:
                    device_parents.add(pdid)

                form = DeviceBookingForm(
                    req.user, data=fd, timezone=self.timezone,
                    parent_child_error=parent_child_error
                )
                if form.is_valid():
                    passable_clashes.extend(form.passable_clash)
                    forms.append(form)
                    clash_approve_needed = clash_approve_needed or form.clash_approval_needed
                    if not self.booking_security.check_create(req, form.instance):
                        return HttpResponseForbidden()
                else:
                    return JsonResponse({
                        "form": ScreenxSerializer(form).get_result(),
                        "clashes": getattr(form, "not_passable_clash", []),
                        "status": False,
                    })
        if clash_approve_needed:
            return JsonResponse({
                "form": ScreenxSerializer(form).get_result(),
                "status": False,
                "passable_clashes": passable_clashes,
                "clash_approve_needed": clash_approve_needed,
            })

        if not forms:
            form = DeviceBookingForm(req.user, data=req.POST, timezone=self.timezone)
            form.is_valid()
            return JsonResponse({
                "form": ScreenxSerializer(form).get_result(),
                "status": False,
            })
        # booking_admins = None
        all_objs = []
        bt = None
        for form in forms:

            obj = form.save()
            bt = obj.BookingTypes(obj.type)
            if bt is obj.BookingTypes.R:
                # if not booking_admins:
                booking_admins = self.get_booking_admins(obj.device)
                mails = [a.email for a in booking_admins if a.email]
                if mails:
                    def get_link(t):
                        key = signing.dumps({
                            "booking_id": obj.pk,
                            "type": t,
                        })
                        return req.build_absolute_uri(
                            reverse(f"{self.url_namespace}:{self.url_name}-actions", args=[key])
                        )
                    extra_context = {
                        "link_approve": get_link(True),
                        "link_reject": get_link(False),
                        "clash": form.passable_clash,
                    }
                    self.send_mail(mails, obj, "booking_request", extra_context)
            all_objs.append(obj)
            all_objs.extend(form.repeat_objects)
        if bt is DeviceBooking.BookingTypes.B:
            self.mail_clash_report(all_objs)
        elif bt is DeviceBooking.BookingTypes.F:
            for obj in all_objs:
                p, clashes, npclash = check_device_available(
                    obj.device, obj.booked_from, obj.booked_to,
                    exclude={"pk": obj.pk},
                    user=obj.user, pass_all=True
                )
                res = defaultdict(list)
                for name, fr, bt, notify in clashes:
                    day = fr.strftime("%Y-%m-%d")
                    res[notify["email"]].append({
                        "name": name,
                        "from": fr,
                        "link": req.build_absolute_uri(
                            f'''{reverse(
                                f"{self.url_namespace}:{self.url_name}-calendar"
                            )}?day={day}'''
                        ),
                    })
                for mail, data in res.items():
                    self.send_mail(
                        [mail], None, "booking_failure_notice", {
                            "failure": obj,
                            "name": obj.device.name,
                            "details": data
                        }
                    )

        return JsonResponse({
            "status": True,
            "message": "Booking created",
        })

    # @utils.BookingSecurity(edit=True)
    def put(self, req, booking_id, *args, **kwargs):
        data = parse_request_data(req)
        form = None
        repeat = data.get("repeating", "this")
        tz = data.get("timezone")
        if tz:
            self.set_tz(tz)
        try:
            instance = self.model.objects.get(pk=booking_id)
            form = self.form(
                req.user, repeat, data=data, instance=instance, timezone=self.timezone
            )
            if form.is_valid():
                clash_approve_needed = form.clash_approval_needed
                if clash_approve_needed:
                    return JsonResponse({
                        "form": ScreenxSerializer(form).get_result(),
                        "status": False,
                        "passable_clashes": form.passable_clash,
                        "clash_approve_needed": clash_approve_needed,
                    })
                form.save()
                return JsonResponse({
                    "status": True,
                    "message": "Booking modified",
                })
            else:
                return JsonResponse({
                    "status": False,
                    "form": ScreenxSerializer(form).get_result()
                })
        except self.model.DoesNotExist:
            return JsonResponse({
                "status": False,
                "message": f"Boking ID ${booking_id} does not exist"
            })

    # @utils.BookingSecurity(edit=True)
    def delete(self, req, booking_id, booking, *args, **kwargs):
        body = req.body
        data = {}
        if body:
            data = json.loads(body)
        repeat = data.get("repeating", "this")
        # obj = DeviceBooking.objects.get(pk=booking_id)
        created_field = self.model._meta.get_field("modified")
        created_field.auto_now = False
        now = timezone.now()
        is_booking = self.model.BookingTypes(booking.type) is self.model.BookingTypes.B
        if repeat == "this":
            # if deleting parent event of repeating event
            # we have to set new parent for rest of the events
            if booking.parent and booking.parent == booking:
                new_parent = self.model.objects.filter(parent=booking.parent).exclude(
                    pk=booking.pk
                ).order_by("booked_from")
                if new_parent:
                    new_parent = new_parent[0]
                    self.model.objects.filter(parent=booking.parent).exclude(
                        pk=booking.pk
                    ).update(parent=new_parent, modified=now)
            if is_booking:
                booking.rejected = True
                booking.modified = now
                booking.save()
            else:
                booking.delete()
        elif repeat == "follow":
            if is_booking:
                booking.rejected = True
                booking.modified = now
                booking.save()
            else:
                booking.delete()
            if booking.parent_id:
                if is_booking:
                    self.model.objects.filter(
                        parent_id=booking.parent_id, booked_from__gt=booking.booked_from
                    ).update(rejected=True, modified=now)
                else:
                    self.model.objects.filter(
                        parent_id=booking.parent_id, booked_from__gt=booking.booked_from
                    ).delete()

        elif repeat == "all":
            if is_booking:
                if booking.parent_id:
                    self.model.objects.filter(parent_id=booking.parent_id).update(
                        rejected=True, modified=now
                    )
                else:
                    booking.rejected = True
                    booking.modified = now
                    booking.save()
            else:
                booking.parent.delete()
        created_field.auto_now = True
        return JsonResponse({
            "status": True,
            "message": "Booking deleted"
        })

    # @utils.BookingSecurity(approve=True)
    def patch(self, req, booking_id, booking, *args, **kwargs):
        # booking = DeviceBooking.objects.get(pk=booking_id)
        data = json.loads(req.body)
        at = data.get("type") == "approve"
        self.approve(booking, at, data.get("reason"))

        return JsonResponse({
            "status": True,
            "message": f"Booking {'approved' if at else 'rejected'}",
        })


class BookingSecurityBase(abc.ABC):

    @abc.abstractmethod
    def model(self):
        pass

    @classmethod
    @abc.abstractmethod
    def get_permissions(cls):
        pass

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
                if not req.user.has_perms(self.permissions):
                    return HttpResponseForbidden()
            bid = kwargs.get("booking_id")
            if bid:
                try:
                    booking = self.model.objects.select_related().get(pk=kwargs["booking_id"])
                    kwargs["booking"] = booking
                    if self.edit:
                        if not self.check_edit(req, booking):
                            return HttpResponseForbidden()
                    elif self.approve:
                        if not self.check_approve(req, booking):
                            return HttpResponseForbidden()
                except self.model.DoesNotExist:
                    return HttpResponseNotFound()
            return fc(actions, req, **kwargs)
        return ret

    def check_edit(self, req, booking):
        user = req.user
        BTS = self.model.BookingTypes
        bt = BTS(booking.type)
        perms = self.get_permissions(user, booking)
        if bt in (BTS.M, BTS.F):
            return perms["administrate"]
            # return user.has_perm("sxbooking.administerate_booking")
        # if booking.user != user and not user.has_perm("sxbooking.change_booking_user"):
        if booking.user != user and not perms["change_user"]:
            return False
        # if user.has_perm("sxbooking.modify_others_booking"):
        if perms["modify_others"]:
            return True
        if bt is BTS.B:
            # if user.has_perm("sxbooking.create_booking"):
            if perms["book"]:
                return booking.user == user
        return False

    def check_approve(self, req, booking):
        user = req.user
        # if user.has_perm("sxbooking.approve_booking"):
        perms = self.get_permissions(user, booking)
        if perms["approve"]:
            return True
        # device = booking.device
        # if user.has_perm("sxbooking.approve_booking_device"):
        #     if device.users.filter(pk=user.pk):
        #         return True
        #     elif device.parent and device.parent.users.filter(pk=user.pk):
        #         return True
        # return False

    @classmethod
    def check_create(cls, req, booking):
        user = req.user
        BTS = cls.model.BookingTypes
        bt = BTS(booking.type)
        perms = cls.get_permissions(user, booking)
        if bt in (BTS.M, BTS.F):
            return perms["administrate"]
            # return user.has_perm("sxbooking.administerate_booking")
        #     return True
        # if booking.user != user and not user.has_perm("sxbooking.change_booking_user"):
        if booking.user != user and not perms["change_user"]:
            return False
        if bt is BTS.B:
            # return user.has_perm("sxbooking.create_booking")
            return perms["book"]
        elif bt is BTS.R:
            return perms["request"]
            # return user.has_perm("sxbooking.request_booking")
        return False

    @classmethod
    def decorate_actions(cls, actions):
        if not getattr(actions, "__decorated_security", False):
            actions.quick_request_resolve = cls(approve=True)(actions.quick_request_resolve)
            actions.put = cls(edit=True)(actions.put)
            actions.delete = cls(edit=True)(actions.delete)
            actions.patch = cls(approve=True)(actions.patch)
            actions.booking_security = cls
            actions.__decorated_security = True
        return actions
