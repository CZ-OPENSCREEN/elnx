from .views import EventsView

app_name = "event-calendar"

urlpatterns = [
    *EventsView.get_urls()
]
