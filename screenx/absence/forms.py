from django import forms

from sxbooking.forms import BookingFormBase, BOOKING_TYPES
from screenx.forms import ModelField
from .models import Absence


def get_permissions(user, booking=None):
    return {
        "book": True,
        "request": True,
        "approve": user.has_perm("absence.approve"),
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
        for v, lbl in field.choices:
            if not v or fltr(Absence.BookingTypes(v)):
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
        self.filter_choices(tf, lambda ch: perms["approve"] or not ch.request_only)
        self.filter_choices(rff, lambda ch: ch.request_only)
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
