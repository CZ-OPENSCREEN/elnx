import os
import tempfile

from django.urls import path, include
from django.views.generic.base import RedirectView
from django.conf.urls.static import static

from screenx.utils.urls import path as ppath

from screenx import urls_base, views as sx_views, views_errors
from screenx.imports import Import

from .views import (
    ElnxLogin, ElnxProfile, logout_view, ElnxProjectBrowse, DeviceBookingView,
    DeviceBrowse, ManufacturerBrowse
)
from sxnotebook import urls

pb_urls = ElnxProjectBrowse.urls()

handler500 = views_errors.handler500
handler404 = views_errors.handler404

urlpatterns = [
    path("", RedirectView.as_view(url="/notebooks")),
    ppath(
        "projects/",
        include(
            (pb_urls, "projects")
        )
    ),
    path("notebooks/", include((pb_urls, ElnxProjectBrowse.app_namespace))),
    path("notebook/", include((urls.base_urlpatterns, urls.app_name))),
    path("", include(urls_base.urlpatterns)),
    *urls_base.invite(),
    *urls_base.reset_password(),
    path("tags", sx_views.TagsView.as_view(), name="tags"),
    path("login", ElnxLogin.as_view(), name="login"),
    ppath("logout", logout_view, name="logout"),
    ppath("profile", ElnxProfile.as_view(), name="profile"),
    path("booking/device/", include(DeviceBookingView.get_urls())),
    ppath("import", Import.as_view(), name="import"),
    ppath("devices/", include((DeviceBrowse.urls(), DeviceBrowse.app_namespace))),
    ppath(
        "manufacturers/",
        include((ManufacturerBrowse.urls(), ManufacturerBrowse.app_namespace))
    ),
    *static(  # DEBUG only, handled by nginx in production
        "/task-download/",
        document_root=os.path.join(tempfile.gettempdir(), "task-download")
    )
]
