import os

from django.urls import path, include
from django.contrib import admin
from django.views.generic.base import RedirectView
from django.conf import settings
from django.conf.urls.static import static

from django_utils.urls import path as ppath

from screenx import urls_base, views as sx_views
from screenx.absence.views import AbsenceView
from screenx.people_booking.views import PeopleBookingView
# from sxnotebook import views as ntb_views
# from sxnotebook import urls as notebook_urls
from screenx.imports import Import

from .views import ElnxLogin, ElnxProfile, logout_view, ElnxProjectBrowse  # , Test
# from sxnotebook.views import NotebookBrowse
from sxnotebook import urls
from ontology import urls as onto_urls
# DeviceBookingView,

# def fl(u):
#     print(u.pattern, u.name)
#     return u.pattern != ""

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
    # ppath(  # TODO make it better
    #     "notebook/",
    #     include(([
    #         path("", pb_urls[0].callback, name="notebook"),
    #         *notebook_urls.base_urlpatterns
    #     ], "notebook"))
    # ),
    path("", include(urls_base.urlpatterns)),
    *urls_base.invite(),
    *urls_base.reset_password(),
    path("tags", sx_views.TagsView.as_view(), name="tags"),
    path("admin", admin.site.urls),
    path("login", ElnxLogin.as_view(), name="login"),
    ppath("logout", logout_view, name="logout"),
    ppath("profile", ElnxProfile.as_view(), name="profile"),
    path("booking/absence/", include((AbsenceView.get_urls(), "absence"))),
    path("booking/people/", include(PeopleBookingView.get_urls())),
    ppath("ontology", include(onto_urls)),
    ppath("import", Import.as_view(), name="import"),
    # path("test", Test.as_view()),
] + static(
    "/task-download/",
    document_root=os.path.join(settings.CELERY_TMP, "task-download")
)
