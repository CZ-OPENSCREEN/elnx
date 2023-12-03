from django.urls import path, include
from django.contrib import admin
from django_utils.urls import path as ppath

from screenx import urls_base, views_projects
from sxnotebook import urls as notebook_urls

from .views import DeviceBookingView, TapLogin, TapProfile, logout_view

urlpatterns = [
    ppath("", include(notebook_urls)),
    path("", include(urls_base.urlpatterns)),
    ppath(
        "projects/",
        include(
            (views_projects.ProjectBrowse.urls(), views_projects.ProjectBrowse.app_namespace)
        )
    ),
    path("admin", admin.site.urls),
    path("login", TapLogin.as_view(), name="login"),
    ppath("logout", logout_view, name="logout"),
    ppath("profile", TapProfile.as_view(), name="profile"),
]
