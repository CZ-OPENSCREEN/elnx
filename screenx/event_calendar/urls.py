# from django_utils.urls import path as ppath
from .views import EventsView

app_name = "event-calendar"

urlpatterns = [
    *EventsView.get_urls()
]
