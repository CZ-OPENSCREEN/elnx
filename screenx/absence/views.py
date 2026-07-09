# try:
#     import slack_sdk as slack
# except ImportError:
#     slack = None
import logging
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
from .utils import format_notification, this_week_bounds, slack_clients


User = get_user_model()

logger = logging.getLogger(__name__)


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
        try:
            return slack_clients(self.request.user.user_groups.all())
        except Exception as e:
            logger.exception("Slack client init failed")
            msg = [str(e)]
            sm = getattr(self, "slack_message", None)
            if sm:
                msg.insert(0, sm)
            mail_admins("Slack client init failed", "\n".join(msg))

    def post_slack(self, msg, groups=None):
        if settings.ABSENCE_NOTIFICATION_MOCK:
            logger.info("SLACK absence notification %s:\n%s", groups or '', msg)
            return
        self.slack_message = msg
        if self.slack_clients:
            for ug, (client, channel) in self.slack_clients.items():
                if groups is not None and ug not in groups:
                    continue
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

    def approve_type(self, booking):
        return self.model.BookingTypes(booking.request_for)

    def get_email_template(self, name, type, format=None):
        return f"absence/email/{name}_{type}{f'_{format}' if format else ''}.txt"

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
        #  narrow approvers by resources group(s)
        # if getattr(settings, "ABSENCE_FILTER_USERGROUP", False):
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

    @cached_property
    def this_week_bounds(self):
        return this_week_bounds()

    def notify_now(self, obj, day_margin=0):
        sd, ed = self.this_week_bounds[0]
        bf = obj.dbooked_from if obj.whole_day else obj.booked_from.date()
        if bf >= ed:
            bf -= datetime.timedelta(days=day_margin)
        return sd <= bf < ed
        # if obj.whole_day:
        #     return obj.dbooked_from >= sd and obj.dbooked_to < ed
        # else:
        #     return obj.booked_from >= sdt and obj.booked_to < edt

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
            self._booking_action(objects, None)

    def _booking_action(self, objs, name):
        fobj = objs[0]
        for ug in fobj.user.user_groups.all():
            arep = ug.get_settings("absence_slack_reporting")
            if arep == "immediate":
                self.post_slack(
                    format_notification(fobj, name, tz=self.timezone),
                    groups=[ug]
                )
            else:
                if arep == "weekly":
                    span = 0
                elif arep == "2weeks":
                    span = 2
                else:
                    return
                msgs = []
                for obj in objs:
                    if self.notify_now(obj, span):
                        msgs.append(
                            format_notification(obj, name, handle_periodic=True, tz=self.timezone)
                        )
                if msgs:
                    self.post_slack("\n".join(msgs), groups=[ug])
        # msgs = []
        # for obj in objs:
        #     if self.notify_now(obj):
        #         msgs.append(format_notification(obj, name, True, self.timezone))
        # if msgs:
        #     self.post_slack(
        #         "\n".join(msgs)
        #     )

    def booking_changed(self, type, forms, objs):
        self._booking_action(objs, "changed")

    def booking_deleted(self, type, booking):
        self._booking_action([booking], "cancelled")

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
        user = self.request.user
        return bookings.filter(user__user_groups__in=user.user_groups.all())


class AbsenceView(BookingViewBase):
    app = "absence"
    title = "Absence"
    form = AbsenceForm
    url_name = "absence"
    url_namespace = "absence"
    actions = AbsenceActions
    module = "absence"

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
