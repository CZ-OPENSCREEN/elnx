from django.urls import include

from screenx.utils.urls import path as ppath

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
