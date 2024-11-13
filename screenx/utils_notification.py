from collections import defaultdict

from django.core.mail import send_mail
from django.conf import settings

from .models import Notification


class Notify(object):
    def __init__(self, users, obj=None):
        self.messages = defaultdict(lambda: defaultdict(list))
        self.users = list(users)
        self.user_map = {u.pk: u for u in users}
        self.obj = obj
        self.settings = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: True)))
        for key, uid, val, t in Notification.objects.filter(
            user__in=users,
            key__startswith="Project"
        ).values_list("key", "user__pk", "enabled", "type"):
            self.settings[uid][key][t] = val

    def add(self, users, key, message):
        if users is True:
            users = self.users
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
            for type in ["email"]:
                if self.settings[uid][key][type]:
                    self.messages[uid][type].append(message)

    def send(self):
        for usr, types in self.messages.items():
            user = self.user_map.get(usr)
            if not user:
                continue
            if not user.email or not user.is_active:
                continue
            for type, messages in types.items():
                hn = f"handler_{type}"
                if hasattr(self, hn):
                    getattr(self, hn)(user, messages)

    def handler_email(self, user, messages):
        send_mail(
            f"{settings.SITE_TITLE} notification",
            "\n".join(messages),
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
        )
