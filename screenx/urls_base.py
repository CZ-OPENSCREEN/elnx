from django.urls import include, path

from django_utils.urls import path as ppath

from . import views
from . import views_users as vu
from . import utils
from .views_usergroups import UserGroups


urlpatterns = [
    ppath('get_attachment/<int:aid>', views.get_attachment, name="get-attachment"),
    ppath("attachments", views.Attachment.as_view(), name="attachments"),
    ppath("model_autocomplete", utils.model_autocomplete, name="model-autocomplete"),
    ppath("bigrequest", views.BigRequest.as_view(), name="bigrequest"),
    ppath("userdata", views.UserData.as_view(), name="userdata"),
    ppath("usersettings", views.SettingsView.as_view(), name="settings"),
    path('api/', include('api.urls')),
    path("get_urls", views.get_urls, name="get-urls"),
    ppath("object-notifications", vu.object_notifications, name="object-notifications"),
    ppath("task-status/<uuid:task_id>", views.get_task_status, name="get-task-status"),
    ppath(
        "remove-async-download/<uuid:task_id>", views.remove_async_download,
        name="remove-async-download"
    ),
    ppath(
        "unsubscribe-notifications/<str:model>/<str:pk>", vu.unsubscribe_notifications,
        name="unsubscribe-notifications"
    ),
    ppath("usergroup-settings/<int:pk>", UserGroups.as_view(), name="usergroup-settings"),
    ppath("users/", include(
        (vu.UserBrowse.urls(), vu.UserBrowse.app_namespace)
    )),
]


def reset_password(cls=vu.ScreenxPasswordResetView):
    return [
        path("reset_password", cls.as_view(), name="reset-password"),
        path(
            "reset_password/<str:key>", cls.as_view(),
            name="reset-password-key"
        ),
    ]


def invite(invite_cls=views.InviteView, activate_cls=views.ActivateView):
    return [
        ppath("invite", invite_cls.as_view(), perm="screenx.can_invite", name="invite"),
        path("activate/<str:activation_key>", activate_cls.as_view(), name="activate"),
    ]
