from django.contrib.auth import get_user_model, logout  # , models as auth_models
from django.http import HttpResponseRedirect, JsonResponse, HttpResponseForbidden
from django.conf import settings
# from django.db.models import Q
from django.urls import reverse
from django.utils.functional import cached_property

from screenx.views_users import Login, ProfileUpdate
from screenx.forms import UserForm
from screenx.edit import ProjectEdit
from screenx.base import Browse

from sxbooking.views import BookingViewBase, BookingActionsBase, BookingSecurityBase
# from sxbooking.models import BOOKING_TYPES
from sxnotebook.views import NotebookBrowse
from screenx.models import Manufacturer
from screenx.api.serializers import ManufacturerSerializer

from .forms import DeviceBookingForm, get_permissions
from .models import DeviceBooking, Device
from .api.serializers import DeviceSerializer

User = get_user_model()


class ElnxUserForm(UserForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and (self.instance.ldap or not self.instance.has_usable_password()):
            for fn in ["first_name", "last_name", "passwd", "passwd_again"]:
                self.fields[fn].disabled = True


class ElnxLogin(Login):

    def init_data(self):
        ret = super().init_data()
        ret["label"] = settings.LOGIN_LABEL
        ret["defaultRedirect"] = "/"
        ret["reset"] = settings.LOGIN_PASSWORD_RESET
        return ret


def logout_view(req):
    logout(req)
    return HttpResponseRedirect("/")


class ElnxProfile(ProfileUpdate):
    form_class = ElnxUserForm


class DeviceBookingSecurity(BookingSecurityBase):

    model = DeviceBooking

    @classmethod
    def get_permissions(cls, user, booking):
        return get_permissions(user, booking)


@DeviceBookingSecurity.decorate_actions
class DeviceBookingActions(BookingActionsBase):
    model = DeviceBooking
    form = DeviceBookingForm
    url_name = "booking"

    # def get_email_template(self, name, type):
    #     return f"tap/email/{name}_{type}.txt"

    # @cached_property
    # def admin_emails(self):
    #     perm = auth_models.Permission.objects.get_by_natural_key(
    #         "approve_booking", "tap", 'devicebooking'
    #     )
    #     return list(set(User.objects.filter(
    #         Q(groups__permissions=perm) | Q(user_permissions=perm)
    #     ).distinct().values_list("email", flat=True)))

    # def booking_added(self, type, forms, objects):
    #     if type.type == BOOKING_TYPES["request"]:
    #         obj = objects[0]

    #         self.send_mail(
    #             self.admin_emails, obj, "request",
    #             {
    #                 "link_approve": self.quick_approve_link(obj),
    #                 "link_reject": self.quick_reject_link(obj),
    #             }, [obj.user.email]
    #         )
    #     elif type.type == BOOKING_TYPES["booking"]:
    #         obj = objects[0]
    #         if obj.user != self.request.user:
    #             self.send_mail(
    #                 [obj.user.email], obj, "booking",
    #                 {"creator": self.request.user}, self.admin_emails

    #             )

    # def booking_approved(self, booking, objects):
    #     self.send_mail(
    #         [booking.user.email], booking, "request_resolved",
    #         {"type": True}, self.admin_emails
    #     )

    # def booking_rejected(self, booking, objects, reason):
    #     self.send_mail(
    #         [booking.user.email], booking, "request_resolved",
    #         {"type": False, "reason": reason}, self.admin_emails
    #     )

    def post(self, *args, **kwargs):
        msg = self.request.POST.get("messageAdmins")
        if msg:
            try:
                booking = DeviceBooking.objects.get(pk=self.request.POST.get("bookingId"))
                self.send_mail(
                    self.admin_emails, booking, "contact",
                    {"message": msg}, [booking.user.email]
                )
                return JsonResponse({"status": True})
            except Exception as e:
                return JsonResponse({"status": False, "error": str(e)})

        return super().post(*args, **kwargs)


class DeviceBookingView(BookingViewBase):
    app = "device_booking"
    title = "Device booking"
    form = DeviceBookingForm
    url_name = "device-booking"
    # url_namespac.e = "room-booking"
    actions = DeviceBookingActions

    def form_initial(self):
        devices = Device.objects.all()
        if devices.count() == 1:
            return {"resource": devices[0].pk}
        return {}

    @staticmethod
    def get_resources():
        return [
            {
                "id": pk,
                "label": name,
            }
            for pk, name in Device.objects.all().values_list("pk", "name")
        ]


class ElnxProjectEdit(ProjectEdit):

    form_fields = (
        "id", "name", "short_name", "description",
        "status", "access", "user_groups"
    )

    def success_url(self, obj):
        if getattr(self, "read_lost", False):
            return reverse("notebooks:browse")
        return reverse("notebook:project", args=(obj.pk,))


class ElnxProjectBrowse(NotebookBrowse):

    edit_class = ElnxProjectEdit
    batch_edit_enabled = False

    prefilters = []

    filters = {
        **NotebookBrowse.filters,
        "funding": None,
        "financing": None,
        "financing_model": None,
        "public": None,
        "project_parent": None,
        "main_project": None,
    }

    def browse_cfg(self):
        ret = super().browse_cfg()
        ret["subprojects"] = False
        return ret


def user_is_head(user):
    return User.user_groups.through.objects.filter(user=user, head=True).count() > 0


def wrap_view(view):
    def ret(req, *args, **kwargs):
        if not user_is_head(req.user):
            return HttpResponseForbidden()
        return view(req, *args, **kwargs)

    return ret


class DeviceBrowse(Browse):
    model = Device
    serializer = DeviceSerializer
    app_namespace = "devices"
    urls_secured = False
    view_switch = False
    table = True
    batch_edit_enabled = False
    exports = {}

    @classmethod
    def get_permissions(self, user):
        val = user_is_head(user)
        return {
            p: val for p in ["add", "change", "view"]
        }

    @classmethod
    def process_url(cls, url, view, name, kwargs, dpath):
        if name in {"browse", "add", "edit"}:
            return dpath(url, wrap_view(view), name=name)


class ManufacturerBrowse(Browse):
    model = Manufacturer
    serializer = ManufacturerSerializer
    app_namespace = "manufacturers"
    urls_secured = False
    batch_edit_enabled = False
    exports = {}
    edit_exclude = ["tags"]

    @classmethod
    def get_permissions(self, user):
        val = user_is_head(user)
        return {
            p: val for p in ["add", "change", "view"]
        }

    @classmethod
    def process_url(cls, url, view, name, kwargs, dpath):
        if name in "add":
            return dpath(url, wrap_view(view), name=name)
        # if name in {"edit"}:
            # return HttpResponseForbidden()
