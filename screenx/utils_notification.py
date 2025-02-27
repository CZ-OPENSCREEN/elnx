from collections import defaultdict
try:
    import slack_sdk as slack
except ImportError:
    slack = None

# from django.core.mail import send_mail
from django.core.mail import EmailMultiAlternatives
from django.conf import settings
from django.urls import reverse

from .models import Notification

DEV_MARK = getattr(settings, "NOTIFICATION_DEV_MARK", None)


class Notify(object):
    def __init__(self, users, request=None, obj=None):
        self.messages = defaultdict(lambda: defaultdict(list))
        self.users = list(users)
        self.user_map = {u.pk: u for u in users}
        self.obj = obj
        self.request = request
        self.default_settings = {"email": True, "slack": False}
        self.settings = defaultdict(lambda: defaultdict(lambda: {**self.default_settings}))
        for key, uid, val, t in Notification.objects.filter(
            user__in=users,
        ).values_list("key", "user__pk", "enabled", "type"):
            self.settings[uid][key][t] = val

    def add(self, users, key, message):
        if users is True:
            users = self.users

        if isinstance(message, str):
            message = {"message": message}
        if not isinstance(users, list):
            users = [users]
        uids = []
        for u in users:
            uids.append(u if isinstance(u, int) else u.pk)
        # uid = user if isinstance(user, int) else user.pk
        for uid in uids:
            if self.obj:
                cn = self.obj.__class__.__name__
                if not self.settings[uid][f"{cn}.ID-{self.obj.pk}"]["object"]:
                    return
            for type in self.default_settings.keys():
                if self.settings[uid][key][type]:
                    self.messages[uid][type].append(message)

    def send(self, mock=False, **kwargs):
        self.extra = kwargs
        for usr, types in self.messages.items():
            user = self.user_map.get(usr)
            if not user:
                continue
            if not user.is_active:
                continue
            email = False
            errors = []
            for type, messages in types.items():
                if mock:
                    self.handler_mock(user, messages, type)
                    continue
                if type == "email":
                    email = True
                    continue
                hn = f"handler_{type}"
                if hasattr(self, hn):
                    try:
                        getattr(self, hn)(user, messages)
                    except Exception as e:
                        errors.append(str(e))
            if email or errors:
                self.handler_email(user, messages, errors)

    def handler_mock(self, user, messages, type):
        for m in messages:
            print(f"{DEV_MARK or ''}Message for {user.fullname} via {type}: {m.get('message')}")

    def handler_slack(self, user, messages):
        if slack is None:
            raise Exception("Slack notification is not installed")
        posted = False
        missing_name = False
        for ug in user.user_groups.all():
            token = ug.get_settings("slack_api_token")
            if token:
                sname = user.get_settings(f"slack_name_{ug.pk}")
                if not sname:
                    missing_name = True
                client = slack.WebClient(token=token)
                if DEV_MARK:
                    messages = [{"slack": f"*{DEV_MARK}*", "mesage": DEV_MARK}, *messages]
                client.chat_postMessage(
                    channel=sname,
                    text="\n".join([m.get("slack") or m["message"] for m in messages])
                )
                posted = True
        if missing_name and not posted:
            raise Exception("Your slack name is not filled")

    def handler_email(self, user, messages, errors=None):
        if not user.email:
            return
        if self.request:
            unsub = [
                "You can set these notifications in you account {}".format(
                    self.request.build_absolute_uri(reverse("profile"))
                ),
            ]
            if self.obj:
                unsub.append(
                    "or unsubscribe from this particular object via {}".format(
                        self.request.build_absolute_uri(
                            reverse(
                                "unsubscribe-notifications",
                                args=(self.obj.__class__.__name__, self.obj.pk)
                            )
                        )
                    )
                )
        else:
            unsub = []

        errs = []
        if errors:
            errs = ["An arror occured during another notification:", *errors]

        mail_kwa = {}
        if "reply_to" in self.extra:
            mail_kwa["reply_to"] = self.extra["reply_to"]
        if DEV_MARK:
            dm = {"message": DEV_MARK}
            if "email-html" in messages[0]:
                dm["email-html"] = f"<p><b>{DEV_MARK}</b></p>"
            messages = [dm, *messages]
        subject = self.extra.get("subject") or f"{settings.SITE_TITLE} notification"
        if DEV_MARK:
            subject = f"{DEV_MARK} {subject}"
        ema = EmailMultiAlternatives(
            subject,
            "{}\n\n{}\n\n{}".format(
                "\n".join([m["message"] for m in messages]),
                "\n".join(unsub),
                "\n".join(errs)
            ),
            self.extra.get("email_from") or settings.DEFAULT_FROM_EMAIL,
            [user.email],
            **mail_kwa
        )
        mail_html = []
        for mail in messages:
            if "email-html" in mail:
                mail_html.append(mail["email-html"])
        if mail_html:
            if unsub:
                mail_html.extend([f"<p>{u}</p>" for u in unsub])
            if errors:
                mail_html.append(f"<p><b>{errs[0]}</b></p>")
                mail_html.extend([f"<p>{e}</p>" for e in errs[1:]])
            ema.attach_alternative("\n".join(mail_html), "text/html")
        ema.send()
