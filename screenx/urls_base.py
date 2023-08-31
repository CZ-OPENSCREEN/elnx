from django.urls import include, path

from django_utils.urls import path as ppath

from . import views
from . import utils


urlpatterns = [
    ppath('get_attachment/<int:aid>', views.get_attachment, name="get-attachment"),
    ppath("attachments", views.Attachment.as_view(), name="attachments"),
    ppath("model_autocomplete", utils.model_autocomplete, name="model-autocomplete"),
    ppath("bigrequest", views.BigRequest.as_view(), name="bigrequest"),
    ppath("userdata", views.UserData.as_view(), name="userdata"),
    ppath("usersettings", views.SettingsView.as_view(), name="settings"),
    path('api/', include('api.urls')),
    path("get_urls", views.get_urls, name="get-urls"),
]
