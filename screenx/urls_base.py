from urllib.error import HTTPError
from urllib.request import url2pathname, urlopen
from urllib.parse import urlparse

from django.conf import settings
from django.conf.urls.static import static
from django.http import HttpResponse, Http404
from django.urls import include, path, re_path
from django.utils.module_loading import import_string
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from django.contrib.staticfiles.views import serve
from django.core.handlers.exception import response_for_exception
from django_vite.core.asset_loader import DjangoViteAssetLoader

from api.openapi_views import CustomizedSpectacularRedocView
from screenx.utils.urls import path as ppath

from . import views
from .views_autocomplete import model_autocomplete
from . import admin
from . import views_users as vu
from .views_usergroups import UserGroups

if getattr(settings, "URLS_BASE_SECURED", True):
    path_fc = ppath
else:
    path_fc = path


UserBrowse = import_string(getattr(settings, "USER_BROWSE", "screenx.views_users.UserBrowse"))

urlpatterns = [
    path_fc('get_attachment/<int:aid>', views.get_attachment, name="get-attachment"),
    ppath("attachments", views.Attachment.as_view(), name="attachments"),
    path_fc("model_autocomplete", model_autocomplete, name="model-autocomplete"),
    ppath("bigrequest", views.BigRequest.as_view(), name="bigrequest"),
    ppath("userdata", views.UserData.as_view(), name="userdata"),
    ppath("usersettings", views.SettingsView.as_view(), name="settings"),
    path('api/', include('api.urls')),
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path_fc(
        'api/schema/swagger-ui/', SpectacularSwaggerView.as_view(url_name='schema'),
        name='swagger-ui'
    ),
    path_fc(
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
    path("admin/", admin.admin_site.urls),
]


def get_assets(req, path):
    url = DjangoViteAssetLoader.instance().generate_vite_asset_url(req.path)
    try:
        resp = urlopen(url, timeout=5.0)
        return HttpResponse(resp.read(), content_type=resp.getheader("Content-Type"))
    except HTTPError as e:
        return HttpResponse(e.read(), status=e.code, headers=dict(e.hdrs.items()))


def serve_static(req):
    relative_url = req.path.removeprefix(urlparse(settings.STATIC_URL).path)
    file_path = url2pathname(relative_url)
    try:
        return serve(req, file_path)
    except Http404 as e:
        return response_for_exception(req, e)


urlpatterns.extend([
    *static("static/@fs/", get_assets),
    *static("static/node_modules/", get_assets),
    *static("static/packages/", get_assets),
])

if settings.DEBUG:
    urlpatterns.append(re_path("static/.*", serve_static))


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
