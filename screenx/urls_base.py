from django.urls import include, path
from django.conf import settings
from django.utils.module_loading import import_string

from django_utils.urls import path as ppath

from api.openapi_views import CustomizedSpectacularRedocView
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

from . import views
from . import views_users as vu
from . import utils
from .views_usergroups import UserGroups


if getattr(settings, "URLS_BASE_SECURED", True):
    path_fc = ppath
else:
    path_fc = path


UserBrowse = import_string(getattr(settings, "USER_BROWSE", "screenx.views_users.UserBrowse"))

urlpatterns = [
    path_fc('get_attachment/<int:aid>', views.get_attachment, name="get-attachment"),
    ppath("attachments", views.Attachment.as_view(), name="attachments"),
    path_fc("model_autocomplete", utils.model_autocomplete, name="model-autocomplete"),
    ppath("bigrequest", views.BigRequest.as_view(), name="bigrequest"),
    ppath("userdata", views.UserData.as_view(), name="userdata"),
    ppath("usersettings", views.SettingsView.as_view(), name="settings"),
    path('api/', include('api.urls')),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path(
        'api/schema/swagger-ui/', SpectacularSwaggerView.as_view(url_name='schema'),
        name='swagger-ui'
    ),
    path(
        'api/schema/redoc/', CustomizedSpectacularRedocView.as_view(url_name='schema'),
        name='redoc'
    ),
    path("get_urls", views.get_urls, name="get-urls"),
    ppath("object-notifications", vu.object_notifications, name="object-notifications"),
    path_fc("task-status/<uuid:task_id>", views.get_task_status, name="get-task-status"),
    path_fc("tags", views.TagsView.as_view(), name="tags"),
    path_fc(
        "remove-async-task/<uuid:task_id>", views.remove_async_task,
        name="remove-async-task"
    ),
    ppath(
        "unsubscribe-notifications/<str:model>/<str:pk>", vu.unsubscribe_notifications,
        name="unsubscribe-notifications"
    ),
    ppath("usergroup-settings/<int:pk>", UserGroups.as_view(), name="usergroup-settings"),
    ppath("users/", include(
        (UserBrowse.urls(), UserBrowse.app_namespace)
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
