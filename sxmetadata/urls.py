from django.urls import include

from django_utils.urls import path as ppath, re_path

from sxmetadata import views_metadata

urlpatterns = [
    ppath(
        "",
        include((
            views_metadata.TemplateBrowse.urls(),
            views_metadata.TemplateBrowse.app_namespace
        ))
    ),
]
