import os
import tempfile

from django.urls import path, include
from django.contrib import admin
from django.views.generic.base import RedirectView
from django.conf.urls.static import static

from screenx.utils.urls import path as ppath

from screenx import urls_base, views as sx_views
# from screenx.absence.views import AbsenceView
# from screenx.people_booking.views import PeopleBookingView
# from screenx.event_calendar.views import EventsView
# from sxnotebook import views as ntb_views
# from sxnotebook import urls as notebook_urls
from screenx.imports import Import

from .views import (
    ElnxLogin, ElnxProfile, logout_view, ElnxProjectBrowse, DeviceBookingView,
    DeviceBrowse, ManufacturerBrowse
)
# from sxnotebook.views import NotebookBrowse
from sxnotebook import urls
# from ontology import urls as onto_urls

pb_urls = ElnxProjectBrowse.urls()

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
    path("admin/", admin.site.urls),
    path("login", ElnxLogin.as_view(), name="login"),
    ppath("logout", logout_view, name="logout"),
    ppath("profile", ElnxProfile.as_view(), name="profile"),
    # path("booking/absence/", include((AbsenceView.get_urls(), "absence"))),
    # path("booking/people/", include(PeopleBookingView.get_urls())),
    path("booking/device/", include(DeviceBookingView.get_urls())),
    # path(
    #     "booking/events/",
    #     include((EventsView.get_urls(), "event-calendar"))
    # ),
    # ppath("ontology", include(onto_urls)),
    ppath("import", Import.as_view(), name="import"),
    ppath("devices/", include((DeviceBrowse.urls(), DeviceBrowse.app_namespace))),
    ppath(
        "manufacturers/",
        include((ManufacturerBrowse.urls(), ManufacturerBrowse.app_namespace))
    ),
    # path("test", Test.as_view()),
] + static(
    "/task-download/",
    document_root=os.path.join(tempfile.gettempdir(), "task-download")
)
