from .views import PeopleBookingView

urlpatterns = [
    *PeopleBookingView.get_urls()
]
