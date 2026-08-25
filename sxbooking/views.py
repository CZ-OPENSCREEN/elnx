from django.core.signing import BadSignature
import logging
import datetime
import json
import abc
from typing import Literal, Sequence, Any
import pytz
from dateutil.relativedelta import relativedelta
from dateutil.parser import isoparse

from django.views.generic import View
from django.http import (
    JsonResponse, HttpResponseBadRequest, HttpResponseRedirect,
    HttpResponseForbidden, HttpResponseNotFound
)
from django.apps import apps
from django.utils import timezone, functional
from django.utils.datastructures import MultiValueDict
from django.core import signing
# from django.core.mail import EmailMultiAlternatives  # send_mail,
from django.core.exceptions import ValidationError
from django.template.exceptions import TemplateDoesNotExist
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.messages import success, info
from django.conf import settings
from django.template.loader import render_to_string
from django.db.models import QuerySet
from django.db import transaction
# from django.urls import path

from django.utils.safestring import mark_safe

from django_utils.urls import path, user_view_permission

from screenx.base import ScreenxView
from screenx.models import UserSetting
from screenx.forms import ScreenxSerializer
from screenx.utils import parse_request_data
from screenx.utils_notification import Notify

# from .models import DeviceBooking, BOOKING_TYPES
from .models import BOOKING_TYPES, BookingBase
from . import utils
from .forms import get_booking_export_form, BookingFormBase

logger = logging.getLogger(__name__)
User = get_user_model()


class BookingViewBase(ScreenxView):

    app = "booking"

    @property
    @abc.abstractmethod
    def url_name(self) -> str:
        raise NotImplementedError

    # @property
    # @abc.abstractmethod
    # def url_namespace(self):
    #     return

    @property
    @abc.abstractmethod
    def form(self) -> type[BookingFormBase]:
        raise NotImplementedError

    @property
    @abc.abstractmethod
    def actions(self) -> type['BookingActionsBase']:
        raise NotImplementedError

    @staticmethod
    @abc.abstractmethod
    def get_resources() -> Any:
        raise NotImplementedError

    app_name: str | None = None  # may override default app name, used for default view permission
    url_namespace: str | None = None

    @classmethod
    def _get_resources(cls, req):
        return JsonResponse({
            "resources": cls.get_resources()
        })

    def form_initial(self):
        return {}

    def init_data(self, *args, **kwargs):
        model = self.form._meta.model
        booking_types = {}
        settings_key = f"booking.{self.url_name}"
        booking_setings = UserSetting.objects.values_list("settings", flat=True).filter(
            key=settings_key, user=self.request.user,
        ).first() or {}
        for ch in model.BookingTypes:
            booking_types[ch.value] = {
                "name": ch.name,
                "label": ch.label,
                "type": ch.type,
                "color": ch.color,
            }
        ret = {
            **super().init_data(),
            "bookingForm": ScreenxSerializer(
                self.form(
                    user=self.request.user,
                    initial={
                        "user": self.request.user.pk,
                        "period": "weekly",
                        **self.form_initial(),
                    }
                )
            ).get_result(),
            "permissions": self.form.get_permissions(self.request.user),
            # "urlName": f"{self.url_namespace}:{self.url_name}",
            "urlName": utils.get_url_name(self.url_name, self.url_namespace),
            "bookingTypes": booking_types,
            "settings": booking_setings,
            "settingsKey": settings_key,
            "exportForm": ScreenxSerializer(
                self.actions.get_export_form()(initial={
                    "year": timezone.now().year,
                    "user": [self.request.user.pk],
                    "type": [],
                })
            ).get_result(),
            "resourceName": self.actions.resource_name,
        }

        day = self.request.GET.get("day")
        event = self.request.GET.get("event")
        if "rejected" in self.request.GET:
            ret["rejected"] = bool(self.request.GET["rejected"])

        # month = self.request.GET.get("month")
        if day:
            ret["initDay"] = day
        if event:
            try:
                ret["initEvent"] = int(event)
            except (ValueError, TypeError):
                pass
        # elif month:
        #     ret["initMonth"] = month
        booking_switch = getattr(settings, "BOOKING_CALENDARS", None)
        if booking_switch:
            res = []
            vn = self.request.resolver_match.view_name
            for name, label in booking_switch:
                fname = f"{name}-calendar"
                if user_view_permission(self.request.user, name=fname):
                    url = reverse(fname)
                    res.append((url, label, vn == fname))
            ret["calendars"] = res
        return ret

    @classmethod
    def user_bookings(cls, req, month):
        res = []
        fr = None
        # m = req.GET.get("month")
        if month:
            try:
                fr = datetime.datetime.fromisoformat(month)
            except Exception:
                logger.warning("Failed to parse '%s' as month", month, exc_info=True)
        if fr is None:
            fr = datetime.datetime.now()
        fr = fr.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        to = fr + relativedelta(months=1)
        tz = pytz.timezone(req.GET["timezone"])

        model = cls.form._meta.model

        for db in (
            model.objects.filter(user=req.user)
            & (
                model.objects.filter(
                    booked_from__lt=tz.localize(to),
                    booked_to__gt=tz.localize(fr),
                )
                | model.objects.filter(
                    dbooked_from__lte=to,
                    dbooked_to__gte=fr
                )
            )
        ).select_related().order_by("-booked_from", "-dbooked_from"):
            res.append(db.as_json(True, False))

        return JsonResponse({"bookings": res})

    @classmethod
    def get_urls(cls):
        app_name = cls.app_name
        if not app_name:
            app_name = apps.get_containing_app_config(cls.__module__).name
        if "." in app_name:
            app_name = app_name.split(".")[-1]
        model = cls.form._meta.model
        return [
            path(
                "", cls.as_view(), name=f"{cls.url_name}-calendar",
                perm=f"{app_name}.view_{model._meta.model_name}"
            ),
            path("resources", cls._get_resources, name=f"{cls.url_name}-resources"),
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
            path(
                "export/", cls.actions.as_view(),
                name=f"{cls.url_name}-export", kwargs={"export": True}
            ),
        ]


class BookingActionsBase(View):

    # booking_admin_permission = "approve_booking"
    # dfmt = "%Y-%m-%d %H:%M"

    @property
    @abc.abstractmethod
    def form(self) -> type[BookingFormBase]:
        pass

    @property
    @abc.abstractmethod
    def model(self) -> type[BookingBase]:
        pass

    @property
    @abc.abstractmethod
    def url_name(self) -> str:
        pass

    url_namespace: str | None = None

    export_form = None

    email_from: str | None = None

    export_form_extra_fields: Sequence[str] | None = None
    export_form_extra_exclude: Sequence[str] | None = None

    notification_key: str | None = None

    @classmethod
    def get_export_form(cls):
        if cls.export_form:
            return cls.export_form
        return get_booking_export_form(
            cls.model, cls.resource_name,
            extra_fields=cls.export_form_extra_fields,
            extra_exclude=cls.export_form_extra_exclude,
        )

    #  list of extra fields to pullfrom DB to bookings
    booking_extra_fields: Sequence[str] = []

    # may be function to process extra fields into booking item as follows:

    # booking_extra_fields = ["extra_field_1", "extra_field_2"]
    #
    # @staticmethod
    # def  booking_extra(item, values):
    #     item["value 1"] = values[0]
    #     item["value 2"] = values[1]
    booking_extra = None

    resource_id_name: str | None = "resource_id"  # DB id columns name
    resource_name: str | None = "resource"  # form field name

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.timezone = None

    @functional.cached_property
    def _url_name(self):
        return utils.get_url_name(self.url_name, self.url_namespace)

    def booking_approved(self, booking, objects):
        pass

    def booking_rejected(self, booking, objects, reason):
        pass

    def approve_type(self, booking):
        return self.model.BookingTypes.B

    def approve(self, booking, type, reason=None):
        BTS = self.model.BookingTypes

        objs = []
        btype = BTS(booking.type)
        if btype.type == BOOKING_TYPES["request"] and not booking.rejected:
            parent = None
            if booking.parent:
                parent = booking.parent
            else:
                parent = booking
            objs.append(parent)
            objs.extend(self.model.objects.filter(parent=parent))

            for obj in objs:
                if type:
                    obj.type = self.approve_type(obj)
                else:
                    obj.rejected = True
                    if reason:
                        obj.rejected_reason = reason
                obj.save()
            if type:
                self.booking_approved(booking, objs)
            else:
                self.booking_rejected(booking, objs, reason)
            return True
        return False

    def _resolve_link(self, booking, type):
        key = signing.dumps({
            "booking_id": booking.pk,
            "type": type,
            "timezone": self.timezone.zone,
        })
        return self.request.build_absolute_uri(
            reverse(f"{self._url_name}-actions", args=[key])
        )

    def quick_approve_link(self, booking):
        return self._resolve_link(booking, True)

    def quick_reject_link(self, booking):
        return self._resolve_link(booking, False)

    def booking_link(self, day, booking=None):
        return utils.booking_link(
            self.request, day, self.url_name, self.url_namespace, booking.pk if booking else None
        )

    def quick_request_resolve(self, req, *, booking_id, type, booking):
        res = self.approve(booking, type)
        day = (booking.booked_from or booking.dbooked_from).strftime("%Y-%m-%d")
        if res:
            success(req, f"Booking {'Approved' if type else 'Rejected'}")
        else:
            info(req, "Booking status was not changed. (already resolved?)")
        return HttpResponseRedirect(
            f'{reverse(f"{self._url_name}-calendar")}?day={day}'
        )

    def set_tz(self, tz):
        self.timezone = pytz.timezone(tz)
        loc_dt = self.timezone.localize(datetime.datetime.now())
        timezone.activate(loc_dt.tzinfo)

    def custom_filter(self, bookings):
        return bookings

    def get_bookings(self, *args, **kwargs):
        return utils.get_bookings(*args, **kwargs)

    def export(self, req, *args, **kwargs):
        f = self.get_export_form()
        form = f(req.POST)
        res = {}
        if form.is_valid():
            data = form.cleaned_data
            ctz = timezone.get_current_timezone()
            year = data.pop("year")
            date = date_to = None
            if year:
                date = datetime.datetime(year, 1, 1, tzinfo=ctz)
                date_to = date + relativedelta(years=1)
            field_map = {"_type": "type"}
            rejected = req.POST.get("rejected") or None
            if rejected:
                rejected = bool(int(rejected))

            def qfilter(q):
                qp = {}
                for k, v in data.items():
                    if isinstance(v, QuerySet):
                        v = list(v)  # noqa: PLW2901
                    if not v:
                        continue
                    k = field_map.get(k) or k  # noqa: PLW2901
                    qp[f"{k}{'__in' if isinstance(v, list) else ''}"] = v
                if rejected is not None:
                    qp["rejected"] = rejected
                return self.custom_filter(q).filter(**qp)

            res = self.get_bookings(
                self.model, date, date_to, self.resource_id_name,
                self.booking_extra_fields, self.booking_extra,
                qfilter,
            )
        # else:
        #     print(form.errors)
        #     print("nope")
        return JsonResponse(res)

    def get(self, req, *args, key=None, **kwargs):
        if key:
            try:
                val = signing.loads(key)
                if "timezone" in val:
                    self.set_tz(val.pop("timezone"))
                return self.quick_request_resolve(req, **val)
            except BadSignature as e:
                return HttpResponseBadRequest(f"Invalid key value: {e}")
            except Exception as e:
                logger.exception("Invalid key value: '%s'", key)
                return HttpResponseBadRequest(f"Invalid key value: {e}")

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
                if not utils.month_booking_update_check(self.model, date, last_update):
                    return JsonResponse({"bookings": None})

            date_to = date + relativedelta(months=1)
            margin = datetime.timedelta(days=10)
            res = self.get_bookings(
                self.model, date, date_to, self.resource_id_name,
                self.booking_extra_fields, self.booking_extra,
                lambda b: self.custom_filter(b), margin
            )
        except Exception as e:
            logger.warning("Booking calendar failed", exc_info=True)
            return HttpResponseBadRequest(str(e))

        return JsonResponse({
            "bookings": res,
            "date": timezone.now().isoformat(),
        })

    def booking_added(self, type, forms: list[BookingFormBase], objects):
        pass

    @transaction.atomic
    def post(self, req, *args, export=False, **kwargs):
        if export:
            return self.export(req, *args, **kwargs)
        forms = []
        tz = req.POST.get("timezone")
        if tz:
            self.set_tz(tz)

        clash_approve_needed = False
        passable_clashes = []
        for i in req.POST.get(self.resource_name, "").split(","):
            fd = MultiValueDict({**req.POST, self.resource_name: [i]})

            form = self.form(
                fd, user=req.user, timezone=self.timezone,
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
                "form": ScreenxSerializer(forms[-1]).get_result(),
                "status": False,
                "passable_clashes": passable_clashes,
                "clash_approve_needed": clash_approve_needed,
            })

        if not forms:
            form = self.form(req.POST, user=req.user, timezone=self.timezone)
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
            all_objs.append(obj)
            all_objs.extend(form.repeat_objects)

        self.booking_added(bt, forms, all_objs)

        return JsonResponse({
            "status": True,
            "message": "Booking created",
        })

    def booking_changed(self, type, forms: list[BookingFormBase], objs):
        pass

    # @utils.BookingSecurity(edit=True)
    @transaction.atomic
    def put(self, req, booking_id, *args, **kwargs):
        data, _ = parse_request_data(req)
        form = None
        repeat = data.get("repeating", "this")
        tz = data.get("timezone")
        if tz:
            self.set_tz(tz)
        try:
            instance = self.model.objects.get(pk=booking_id)
            form = self.form(
                data, user=req.user, repeat=repeat, instance=instance, timezone=self.timezone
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
                obj = form.save()
                self.booking_changed(
                    obj.BookingTypes(obj.type), [form], [obj, *form.repeat_objects]
                )
                return JsonResponse({
                    "status": True,
                    "message": "Booking modified",
                })
            return JsonResponse({
                "status": False,
                "form": ScreenxSerializer(form).get_result()
            })
        except self.model.DoesNotExist:
            return JsonResponse({
                "status": False,
                "message": f"Boking ID ${booking_id} does not exist"
            })

    def booking_deleted(self, type, booking):
        pass

    @transaction.atomic
    def delete(self, req, booking_id, booking, data, *args, **kwargs):
        repeat = data.get("repeating") or "this"
        user = req.user
        reason = data.get("reason", None)
        tz = data.get("timezone")
        if tz:
            self.set_tz(tz)

        created_field = self.model._meta.get_field("modified")
        created_field.auto_now = False
        now = timezone.now()
        # is_booking = self.model.BookingTypes(booking.type).type == BOOKING_TYPES["booking"]
        soft_delete = data.get("soft")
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
            if soft_delete:
                booking.rejected = True
                booking.modified = now
                booking.rejected_reason = reason
                booking.rejected_by = user
                booking.rejected_date = now
                booking.save()
            else:
                booking.delete()
        elif repeat == "follow":
            if soft_delete:
                booking.rejected = True
                booking.modified = now
                booking.rejected_reason = reason
                booking.rejected_by = user
                booking.rejected_date = now
                booking.save()
            else:
                booking.delete()
            if booking.parent_id:
                if soft_delete:
                    params = {}
                    if booking.whole_day:
                        params["dbooked_from__gt"] = booking.dbooked_from
                    else:
                        params["booked_from__gt"] = booking.booked_from

                    self.model.objects.filter(
                        parent_id=booking.parent_id, **params
                    ).update(
                        rejected=True, modified=now, rejected_reason=reason,
                        rejected_by=user, rejected_date=now,
                    )
                else:
                    self.model.objects.filter(
                        parent_id=booking.parent_id, booked_from__gt=booking.booked_from
                    ).delete()

        elif repeat == "all":
            if soft_delete:
                if booking.parent_id:
                    self.model.objects.filter(parent_id=booking.parent_id).update(
                        rejected=True, modified=now, rejected_reason=reason,
                        rejected_by=user, rejected_date=now
                    )
                else:
                    booking.rejected = True
                    booking.modified = now
                    booking.rejected_reason = reason
                    booking.rejected_by = user
                    booking.rejected_date = now
                    booking.save()
            else:
                booking.parent.delete()

        self.booking_deleted(
            booking.BookingTypes(booking.type),
            booking
        )
        created_field.auto_now = True
        return JsonResponse({
            "status": True,
            "message": "Booking deleted"
        })

    @transaction.atomic
    def patch(self, req, booking_id, booking, data, *args, **kwargs):
        # booking = DeviceBooking.objects.get(pk=booking_id)
        # data = json.loads(req.body)
        at = data.get("type") == "approve"
        tz = data.get("timezone")
        if tz:
            self.set_tz(tz)
        self.approve(booking, at, data.get("reason"))

        return JsonResponse({
            "status": True,
            "message": f"Booking {'approved' if at else 'rejected'}",
        })

    def get_email_context(self, booking):
        req = self.request
        day = (booking.booked_from or booking.dbooked_from).strftime("%Y-%m-%d")
        link = req.build_absolute_uri(
            reverse(f"{self._url_name}-calendar")
        )
        link = mark_safe(f"{link}?day={day}")
        link_event = mark_safe(f"{link}&event={booking.pk}")
        user = booking.user
        uname = user.username
        if user.last_name:
            names = [user.last_name]
            if user.first_name:
                names.insert(0, user.first_name)
            uname = " ".join(names)

        return {
            "user": user,
            # "device": booking.device,
            "date": {
                "from": booking.dbooked_from if booking.whole_day else booking.booked_from,
                "to": booking.dbooked_to if booking.whole_day else booking.booked_to,
            },
            "booking": booking,
            "booking_type": booking.BookingTypes(booking.type),
            "link": link,
            "link_event": link_event,
            "html": False,
            "site_title": settings.SITE_TITLE,
            "user_name": uname,
        }

    @abc.abstractmethod
    def get_email_template(self, name: str, type: str, format=None) -> str:
        """
        Get path to email template
        @name: str - template name (parameter got from send_mail template_name argument)
        @type: str - template type: subject|body

        return str - template path
        """
        raise NotImplementedError

    def send_mail(self, to, booking, template_name, extra_context=None, reply_to=None):
        if not self.notification_key:
            return
        context = self.get_email_context(booking) if booking else {}
        if extra_context:
            context.update(extra_context)

        subject = render_to_string(
            template_name=self.get_email_template(template_name, "subject"),
            context=context,
            request=self.request,
        )

        message = render_to_string(
            template_name=self.get_email_template(template_name, "body"),
            context=context,
            request=self.request,
        )

        fmts = {"message": message}

        try:
            htmlt = self.get_email_template(template_name, "body", "html")
            if htmlt:
                message_html = render_to_string(
                    template_name=htmlt,
                    context={**context, "html": True},
                    request=self.request,
                )
                fmts["email-html"] = message_html
        except TemplateDoesNotExist:
            pass

        try:
            slackt = self.get_email_template(template_name, "body", "slack")
            if slackt:
                message_slack = render_to_string(
                    template_name=slackt,
                    context={**context},
                    request=self.request,
                )
                fmts["slack"] = message_slack
        except TemplateDoesNotExist:
            pass

        n = Notify(to, self.request)
        n.add(True, self.notification_key, fmts)
        n.send(
            subject=subject, reply_to=reply_to,
            email_from=self.email_from
        )

        # mail = EmailMultiAlternatives(
        #     subject, message, self.email_from or settings.DEFAULT_FROM_EMAIL, to,
        #     reply_to=reply_to
        # )
        # mail.attach_alternative(message_html, "text/html")
        # mail.send()

        # send_mail(
        #     subject, message,
        #     self.email_from or settings.DEFAULT_FROM_EMAIL,
        #     to, html_message=message_html, reply_to=reply_to,
        # )


class BookingSecurityBase(abc.ABC):

    @property
    @abc.abstractmethod
    def model(self) -> type[BookingBase]:
        raise NotImplementedError

    @classmethod
    @abc.abstractmethod
    def get_permissions(cls, user, booking) -> dict[str, bool | int]:
        raise NotImplementedError

    def __init__(
        self, permissions=None, edit=False, delete=False,
        approve=False, parse_body: str | Literal[False] = False,
    ):
        if isinstance(permissions, str):
            permissions = (permissions, )

        self.permissions = permissions
        self.edit = edit
        self.approve = approve
        self.parse_body = parse_body
        self.delete = delete
        # self.fn = function

    def __call__(self, fc):
        def ret(actions, req, **kwargs):
            # user = req.user
            if self.permissions:
                if not req.user.has_perms(self.permissions):
                    return HttpResponseForbidden()
            bid = kwargs.get("booking_id")
            data = {}
            if self.parse_body:
                body = req.body
                if body:
                    if self.parse_body == "json":
                        data = json.loads(body)
                    else:
                        data, _ = parse_request_data(req)
                kwargs["data"] = data

            if bid:
                try:
                    booking = self.model.objects.select_related().get(pk=kwargs["booking_id"])
                    kwargs["booking"] = booking
                    if self.edit:
                        if not self.check_edit(req, booking, data):
                            return HttpResponseForbidden()
                    elif self.approve:
                        if not self.check_approve(req, booking):
                            return HttpResponseForbidden()
                    elif self.delete:
                        if not self.check_delete(req, booking, data):
                            return HttpResponseForbidden()
                except self.model.DoesNotExist:
                    return HttpResponseNotFound()
                except ValidationError as e:

                    return JsonResponse({
                        "status": False,
                        "message": e.message,
                    })
            return fc(actions, req, **kwargs)
        return ret

    def check_edit(self, req, booking, data):
        user = req.user
        BTS = self.model.BookingTypes
        bt = BTS(booking.type)
        perms = self.get_permissions(user, booking)
        if bt.type in (BOOKING_TYPES["maintenance"], BOOKING_TYPES["failure"]):
            return perms["administrate"]
        if booking.user.pk != int(data.get("user") or 0) and not perms["change_user"]:
            return False
        if perms["modify_others"]:
            return True
        if bt.type == BOOKING_TYPES["booking"]:
            if perms["book"]:
                return booking.user == user
        return False

    def check_approve(self, req, booking):
        user = req.user
        perms = self.get_permissions(user, booking)
        if perms["approve"]:
            return True
        return None

    def check_delete(self, req, booking, data):
        perms = self.get_permissions(req.user, booking)
        if data.get("soft", False):
            if req.user == booking.user:
                return True
                # if timezone.now() > (booking.booked_from or booking.dbooked_from):
                # raise ValidationError("Cannot cancel booking after it has started")
            return perms["administrate"]

        return perms["administrate"]

    @classmethod
    def check_create(cls, req, booking):
        user = req.user
        BTS = cls.model.BookingTypes
        bt = BTS(booking.type)
        perms = cls.get_permissions(user, booking)
        if bt.type in (BOOKING_TYPES["maintenance"], BOOKING_TYPES["failure"]):
            return perms["administrate"]
        if booking.user != user and not perms["change_user"]:
            return False
        if bt.type == BOOKING_TYPES["booking"]:
            return perms["book"]
        if bt.type == BOOKING_TYPES["request"]:
            return perms["request"]
        return False

    @classmethod
    def decorate_actions(cls, actions):
        if not getattr(actions, "__decorated_security", False):
            actions.quick_request_resolve = cls(approve=True)(actions.quick_request_resolve)
            actions.put = cls(edit=True, parse_body="multipart")(actions.put)
            actions.delete = cls(delete=True, parse_body="json")(actions.delete)
            actions.patch = cls(approve=True, parse_body="json")(actions.patch)
            actions.booking_security = cls
            actions.__decorated_security = True
        return actions
