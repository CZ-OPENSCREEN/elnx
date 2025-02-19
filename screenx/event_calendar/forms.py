from screenx.forms import ModelField, ModelMultipleField
from sxbooking.forms import BookingFormBase

from .models import Event


def get_permissions(user, booking=None):
    return {
        "book": True,
        "request": False,
        "approve": False,
        "administrate": False,
        "modify_others": False,
        "change_user": False,
        "user_id": user.pk,
    }


class EventForm(BookingFormBase):
    class Meta:
        model = Event
        field_classes = {
            "user": ModelField,
            "users": ModelMultipleField,
        }
        exclude = ["parent", "rejected_by"]

    @classmethod
    def get_permissions(cls, user):
        return get_permissions(user)

    def check_resource_available(self, *args, **kwargs):
        return True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.new = self.instance.pk is None
        self.init_users = set() if self.new else set(self.instance.users.all())
        print(self.init_users)

        self.fields["label"].required = True
