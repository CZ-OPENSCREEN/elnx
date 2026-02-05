from django import forms
from django.conf import settings

from sxbooking.forms import BookingFormBase, BOOKING_TYPES, get_booking_export_form
from screenx.forms import ModelField
from .models import Absence
from screenx.models import UserToGroup


def get_permissions(user, booking=None):
    approve = False

    # has permission
    approve_perm = user.has_perm("absence.approve")

    # set of groups where user is head
    groups_head = set(UserToGroup.objects.filter(user=user, head=True).values_list(
        "usergroup_id", flat=True
    ))

    if booking:
        # resource's group
        res_groups = set(booking.resource.user_groups.all().values_list("pk", flat=True))
        approve = len(res_groups & groups_head) > 0
        if not approve:
            # group intersection of user and resource
            # group_is = True
            all_groups = set(user.user_groups.all().values_list("pk", flat=True))
            group_is = len(all_groups & res_groups) > 0
            # if getattr(settings, "ABSENCE_FILTER_USERGROUP", False):
            approve = approve_perm and group_is
    else:
        approve = len(groups_head) > 0 or approve_perm

    return {
        "book": True,
        "request": True,
        "approve": approve,
        "administrate": False,
        "modify_others": False,
        "change_user": False,
        "user_id": user.pk,
    }


class AbsenceForm(BookingFormBase):

    class Meta:
        model = Absence

        field_classes = {
            "resource": ModelField,
            "user": ModelField,
        }
        widgets = {
            "resource": forms.HiddenInput,
        }
        exclude = ["parent", "rejected_by"]

    def filter_choices(self, field, fltr):
        res = []
        allowed_types = set(self.ug.get_settings("absence_types"))
        allowed_types.add("request")
        # if self.instance.pk:
        #     allowed_types.add(self.instance.type)
        for v, lbl in field.choices:
            if not v or (v in allowed_types and fltr(Absence.BookingTypes(v))):
                res.append((v, lbl))
        field.choices = res

    def __init__(self, *args, **kwargs):
        if "initial" not in kwargs:
            kwargs["initial"] = {}
        kwargs["initial"]["whole_day"] = True
        user = kwargs["user"]
        kwargs["initial"]["resource"] = user.pk
        super().__init__(*args, **kwargs)
        tf = self.fields['type']
        rff = self.fields['request_for']
        perms = self.get_permissions(self.user)
        self.ug = self.user.user_groups.all().order_by("pk").first()
        rqt = set(self.ug.get_settings("absence_request_types"))
        # if self.instance.pk and self.instance.type not in rqt:
        #     rqt.add(self.instance.type)

        self.filter_choices(rff, lambda ch: ch.value in rqt)
        add = set()
        if len(rff.choices) == 1:
            add.add("request")
        self.filter_choices(
            tf,
            lambda ch: (
                ch.value not in add
                and (perms["approve"] or ch.value not in rqt)
            )
        )
        if add:
            tf.initial = tf.choices[0][0]
        # ch = []
        # for v, lb in tf.choices:
        #     if perms["approve"] or not Absence.BookingTypes(v).request_only:
        #         ch.append((v, lb))
        # tf.choices = ch
        # tf.choices = filter(
        #     lambda v, lb: ,
        #     list(tf.choices)
        # )

    def clean(self):
        cd = self.cleaned_data
        rt = Absence.BookingTypes(cd["type"])
        rqt = set(self.ug.get_settings("absence_request_types"))
        if rt.value in rqt:
            if self.instance.pk:
                self.add_error("type", "Approved booking cannot be modified")
        else:
            if rt.type == BOOKING_TYPES["request"]:
                if not cd.get("request_for"):
                    f = self.fields["request_for"]
                    self.add_error("request_for", f.error_messages["required"])
        super().clean()

    @classmethod
    def get_permissions(cls, user):
        return get_permissions(user)

    def check_resource_available(self, *args, **kwargs):
        return True


# BookingExportBase = get_booking_export_form(Absence, "resource")


# class AbsenceExportForm(BookingExportBase):
#     class Meta(BookingExportBase.Meta):
#         fields = ["user", "rejected"]
