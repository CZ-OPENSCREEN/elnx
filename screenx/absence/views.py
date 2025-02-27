try:
    import slack_sdk as slack
except ImportError:
    slack = None
import datetime

from django.contrib.auth.models import Permission
from django.contrib.auth import get_user_model
from django.utils.functional import cached_property
from django.conf import settings
from django.core.mail import mail_admins
from django.db.models import Q

from sxbooking.views import BookingViewBase, BookingActionsBase, BookingSecurityBase
from sxbooking.models import BOOKING_TYPES
from screenx.models import UserToGroup

from .forms import AbsenceForm, get_permissions  # , AbsenceExportForm
from .models import Absence


User = get_user_model()


class AbsenceSecurity(BookingSecurityBase):

    model = Absence

    @classmethod
    def get_permissions(cls, user, booking):
        return get_permissions(user, booking)


@AbsenceSecurity.decorate_actions
class AbsenceActions(BookingActionsBase):
    model = Absence
    form = AbsenceForm
    url_name = "absence"
    url_namespace = "absence"
    resource_id_name = "user__pk"
    booking_extra_fields = ["note", "request_for"]

    export_form_extra_exclude = ["note", "request_for", "resource"]
    notification_key = "absence_calendar"
    # export_form = AbsenceExportForm

    @cached_property
    def slack_clients(self):
        res = []
        if slack:
            token = getattr(settings, "ABSENCE_SLACK_TOKEN", None)
            channel = getattr(settings, "ABSENCE_SLACK_CHANNEL", None)
            tch = []
            if not token and not channel:
                tch = []
                for ug in self.request.user.user_groups.all():
                    t, ch = ug.get_settings("slack_api_token", "absence_slack_channel")
                    if t and ch:
                        tch.append((t, ch))
            else:
                tch = [(token, channel)]
            for token, channel in tch:
                if not channel.startswith("#"):
                    channel = f"#{channel}"
                # self.slack_channel = channel
                try:
                    # return slack.WebClient(token=token)
                    res.append((slack.WebClient(token=token), channel))
                except Exception as e:
                    if settings.DEBUG:
                        raise
                    else:
                        msg = [str(e)]
                        sm = getattr(self, "slack_message", None)
                        if sm:
                            msg.insert(0, sm)
                        mail_admins("Slack client init failed", "\n".join(msg))
        return res

    def post_slack(self, msg):
        self.slack_message = msg
        if self.slack_clients:
            for client, channel in self.slack_clients:
                try:
                    client.chat_postMessage(
                        channel=channel,
                        text=msg
                    )
                except Exception as e:
                    if settings.DEBUG:
                        raise
                    else:
                        mail_admins("Slack send message failed", "\n".join([msg, str(e)]))

    def fd(self, d):
        if isinstance(d, datetime.datetime):
            d = d.astimezone(self.timezone)
            return f"{d.strftime('%a')} {d.date()} {d.time().strftime('%H:%M')}"
        else:
            return f"{d.strftime('%a')} {str(d)}"

    def approve_type(self, booking):
        return self.model.BookingTypes(booking.request_for)

    def date_range(self, booking):
        date_range = ""
        if booking.dbooked_from:
            fr, to = booking.dbooked_from, booking.dbooked_to
        else:
            fr, to = booking.booked_from, booking.booked_to
        if fr == to:
            date_range = self.fd(fr)
        else:
            date_range = f"{self.fd(fr)} - {self.fd(to)}"
        return date_range

    def get_email_template(self, name, type, fmt=None):
        return f"absence/email/{name}_{type}{f'_{fmt}' if fmt else ''}.txt"

    @property
    def approvers(self):
        perm = Permission.objects.get_by_natural_key(
            "approve", "absence", "absence",
        )
        # filter useres with approve permission
        req = User.objects.filter(
            Q(groups__permissions=perm) | Q(user_permissions=perm)
        )
        extra = []

        # if groups are active
        if getattr(settings, "ABSENCE_FILTER_USERGROUP", False):
            # narrow approvers by resources group(s)
            rugs = self.booking.resource.user_groups.all()
            req = req.filter(user_groups__in=rugs)

            # also add group heads
            extra = [
                utg.user for utg
                in UserToGroup.objects.filter(
                    usergroup__in=rugs, head=True
                ).select_related("user")
            ]

        ret = set([*req, *extra])

        if not ret:
            ret = [
                u for u in User.objects.filter(
                    is_superuser=True
                )
            ]

        return ret

    def booking_label(self, booking):
        btype = booking.BookingTypes(booking.type)
        ret = [btype.label]
        if booking.label:
            ret.append(booking.label)
        return " ".join(ret)

    def booking_added(self, type, forms, objects):
        if type.type == BOOKING_TYPES["request"]:
            obj = objects[0]
            self.booking = obj
            apps = self.approvers
            if apps:
                self.send_mail(
                    apps, obj, "absence_request",
                    {
                        "link_approve": self.quick_approve_link(obj),
                        "link_reject": self.quick_reject_link(obj),
                        "period": obj.PeriodChoices(obj.period) if obj.period else None,
                        "request_type": Absence.BookingTypes(obj.request_for),
                    }, reply_to=[obj.user.email]
                )

        else:
            obj = objects[0]
            self.post_slack(
                f"{obj.user.fullname} will be {self.date_range(obj)} on "
                f"{'periodic ' if obj.period is not None else ''}"
                f"{self.booking_label(obj)}"
                f"{f': {obj.note}' if obj.note else ''}"
            )

    def _booking_action(self, obj, name):
        self.post_slack(
            f"{obj.user.fullname} {name} his/hers {'periodic ' if obj.period is not None else ''}"
            f"{self.booking_label(obj)}  on {self.date_range(obj)}"
            f"{f': {obj.note}' if obj.note else ''}"
        )

    def booking_changed(self, type, forms, objects):
        self._booking_action(objects[0], "changed")

    def booking_deleted(self, type, obj):
        self._booking_action(obj, "cancelled")

    def request_resolved(self, booking, type, reason=None):
        self.send_mail(
            [booking.user], booking, "absence_resolved",
            {"type": type, "approved_by": self.request.user, "reason": reason},
            reply_to=[self.request.user.email]
        )

    def booking_approved(self, booking, objects):
        self.request_resolved(booking, True)
        self.booking_added(booking.BookingTypes(booking.type), [], [booking])

    def booking_rejected(self, booking, objects, reason):
        self.request_resolved(booking, False, reason)

    def custom_filter(self, bookings):
        if getattr(settings, "ABSENCE_FILTER_USERGROUP", False):
            user = self.request.user
            return bookings.filter(user__user_groups__in=user.user_groups.all())
        return bookings


class AbsenceView(BookingViewBase):
    app = "absence"
    title = "Absence"
    form = AbsenceForm
    url_name = "absence"
    url_namespace = "absence"
    actions = AbsenceActions
    module = "absence"

    # def init_data(self):
    #     ret = super().init_data()
    #     res = {"active": True}
    #     grp = getattr(settings, "ABSENCE_USER_GROUP", None)
    #     if grp:
    #         res["groups__name__in"] = [grp]
    #     ret["user_filter"] = res
    #     return ret

    @staticmethod
    def get_resources():
        res = []
        for pk, uname, fn, ln in User.objects.all().values_list(
            "pk", "username", "first_name", "last_name"
        ):
            n = [fn, ln]
            label = " ".join([x for x in n if x])
            res.append(
                {
                    "id": pk,
                    "label": label or uname,
                }
            )
        return res
