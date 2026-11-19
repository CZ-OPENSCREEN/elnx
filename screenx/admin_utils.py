from django.contrib.admin.views.main import ChangeList
from django.http import HttpResponseRedirect
from django.contrib.auth import authenticate, login
from django.contrib import admin
from django.contrib.messages import error, success
from django.contrib.auth.admin import UserAdmin
from django.urls import reverse
from django.utils.html import format_html_join
from django.urls import path

from screenx.views_users import RegistrationView

import logging

logger = logging.getLogger(__name__)


def re_invite_action(cls=RegistrationView):

    @admin.action(description="Re-invite selected user")
    def re_invite(modeladmin, request, queryset):
        for obj in queryset:
            if obj.is_active:
                error(request, "Only inactive users can be re-invited")
                return
        rv = cls(request=request)
        for obj in queryset:
            obj.username = f"__TEMP_{obj.email}"
            # activation is allowed only for accounts which have never logged in
            obj.last_login = None
            if not obj.has_usable_password():
                obj.password = ""
            obj.save()
            rv.send_activation_email(obj)
        success(request, f"{queryset.count()} user(s) re-invited")

    return re_invite


def become_user(req, username):
    logger.warning(
        "User %s (id=%s) is switching identity to %s", req.user, req.user.pk, username
    )
    ausr = authenticate(req, username=username, allow_password_bypass=True)
    if ausr:
        login(req, ausr)
    return HttpResponseRedirect("/")


class ScreenxUserActions(UserAdmin):

    become_user = False
    other_row_actions = None

    reinvite = False
    other_actions = None

    @property
    def _actions(self):
        actions = []
        if self.become_user:
            actions.append(
                (
                    (
                        "become_user/<str:username>", lambda obj: (obj.username, ),
                        become_user, "become_user"
                    ),
                    "Become"
                )
            )
        actions.extend(self.other_row_actions or [])
        return actions

    def user_actions(self, obj):
        return format_html_join(
            " ",
            """<a class='button' href='{}'>
                   {}
               </a>
            """,
            ((reverse(f"admin:{name}", args=args(obj)), label)
             for (_url, args, _fc, name), label in self._actions)
        )
    user_actions.short_description = "Actions"

    def get_urls(self):
        ret = []
        for (url, args, fc, name), label in self._actions:
            ret.append(
                path(url, fc, name=name)
            )
        return [*ret, *super().get_urls()]
        # return [
        #     path(
        #         'become_user/<str:username>', become_user, name="become_user"
        #     ), *super().get_urls()
        # ]


# https://hakibenita.com/how-to-add-a-text-filter-to-django-admin
class InputFilter(admin.SimpleListFilter):
    template = 'admin/input_filter.html'

    def lookups(self, request, model_admin):
        # Dummy, required to show the filter.
        return (("", ""),)

    def choices(self, changelist: ChangeList):
        # Grab only the "all" option.
        all_choice = next(super().choices(changelist))
        all_choice['query_parts'] = (  # type: ignore
            (k, v if isinstance(v, str) else ",".join(v))
            for k, v in changelist.get_filters_params().items()
            if k != self.parameter_name
        )
        yield all_choice
