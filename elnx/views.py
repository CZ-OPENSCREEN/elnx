from django.contrib.auth import get_user_model, logout  # , models as auth_models
from django.http import HttpResponseRedirect  # , JsonResponse
# from django.db.models import Q
# from django.utils.functional import cached_property
# from django import forms

# from django_python3_ldap import ldap

# from sxbooking.views import BookingViewBase, BookingActionsBase, BookingSecurityBase
# from screenx.base import ScreenxView
from django.urls import reverse
# from screenx.base import ScreenxView
from screenx.views_users import Login, ProfileUpdate
from screenx.forms import UserForm  # , ObjectInlineFormSet
# from screenx.forms_edit import ProjectRoleForm
# from screenx.models import Project, ProjectRole
from screenx.edit import ProjectEdit
# from sxbooking.models import BOOKING_TYPES
from sxnotebook.views import NotebookBrowse

# from .forms import DeviceBookingForm, get_permissions
# from .models import DeviceBooking, Device

User = get_user_model()


class ElnxUserForm(UserForm):

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and (self.instance.ldap or not self.instance.has_usable_password()):
            # with ldap.connection() as conn:
                # u = conn.has_user(username=self.instance.username) or self.instance.ldap
            for fn in ["first_name", "last_name", "passwd", "passwd_again"]:
                self.fields[fn].disabled = True


class ElnxLogin(Login):
    # app = "login"

    def init_data(self):
        ret = super().init_data()
        ret["label"] = "ELNX login (use IMG credentials)"
        ret["defaultRedirect"] = "/"
        ret["reset"] = False
        return ret


def logout_view(req):
    logout(req)
    return HttpResponseRedirect("/")


class ElnxProfile(ProfileUpdate):
    form_class = ElnxUserForm


# class DeviceBookingSecurity(BookingSecurityBase):

#     model = DeviceBooking

#     @classmethod
#     def get_permissions(cls, user, booking):
#         return get_permissions(user, booking)


# @DeviceBookingSecurity.decorate_actions
# class DeviceBookingActions(BookingActionsBase):
#     model = DeviceBooking
#     form = DeviceBookingForm
#     url_name = "booking"

#     def get_email_template(self, name, type):
#         return f"tap/email/{name}_{type}.txt"

#     @cached_property
#     def admin_emails(self):
#         perm = auth_models.Permission.objects.get_by_natural_key(
#             "approve_booking", "tap", 'devicebooking'
#         )
#         return list(set(User.objects.filter(
#             Q(groups__permissions=perm) | Q(user_permissions=perm)
#         ).distinct().values_list("email", flat=True)))

#     def booking_added(self, type, forms, objects):
#         if type.type == BOOKING_TYPES["request"]:
#             obj = objects[0]

#             self.send_mail(
#                 self.admin_emails, obj, "request",
#                 {
#                     "link_approve": self.quick_approve_link(obj),
#                     "link_reject": self.quick_reject_link(obj),
#                 }, [obj.user.email]
#             )
#         elif type.type == BOOKING_TYPES["booking"]:
#             obj = objects[0]
#             if obj.user != self.request.user:
#                 self.send_mail(
#                     [obj.user.email], obj, "booking",
#                     {"creator": self.request.user}, self.admin_emails

#                 )

#     def booking_approved(self, booking, objects):
#         self.send_mail(
#             [booking.user.email], booking, "request_resolved",
#             {"type": True}, self.admin_emails
#         )

#     def booking_rejected(self, booking, objects, reason):
#         self.send_mail(
#             [booking.user.email], booking, "request_resolved",
#             {"type": False, "reason": reason}, self.admin_emails
#         )

#     def post(self, *args, **kwargs):
#         msg = self.request.POST.get("messageAdmins")
#         if msg:
#             try:
#                 booking = DeviceBooking.objects.get(pk=self.request.POST.get("bookingId"))
#                 self.send_mail(
#                     self.admin_emails, booking, "contact",
#                     {"message": msg}, [booking.user.email]
#                 )
#                 return JsonResponse({"status": True})
#             except Exception as e:
#                 return JsonResponse({"status": False, "error": str(e)})

#         return super().post(*args, **kwargs)


# class DeviceBookingView(BookingViewBase):
#     app = "tap_booking"
#     title = "Tap booking"
#     form = DeviceBookingForm
#     url_name = "booking"
#     # url_namespac.e = "room-booking"
#     actions = DeviceBookingActions

#     def form_initial(self):
#         devices = Device.objects.all()
#         if devices.count() == 1:
#             return {"resource": devices[0].pk}
#         return {}

#     @staticmethod
#     def get_resources():
#         return [
#             {
#                 "id": pk,
#                 "label": name,
#             }
#             for pk, name in Device.objects.all().values_list("pk", "name")
#         ]


# class Test(ScreenxView):
#     app = "test"

# class ElnxProjectForm(NotebookBrowse.edit_class.form):

#     class Meta(NotebookBrowse.edit_class.form.Meta):
#         fields = (
#             "id", "name", "short_name", "description",
#             "status", "access", "user_groups"
#         )


class ElnxProjectEdit(ProjectEdit):

    form_fields = (
        "id", "name", "short_name", "description",
        "status", "access", "user_groups"
    )
    # form = ElnxProjectForm

    # def __init__(self, *args, **kwargs):
    #     rf = self.roles_form.form.base_fields["role"]
    #     # rf.choices = filter(
    #     #     lambda x: x[0] in {'', 'supervisor', 'researcher', 'reader'},
    #     #     rf.choices
    #     # )
    #     super().__init__(*args, **kwargs)

    def success_url(self, obj):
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
