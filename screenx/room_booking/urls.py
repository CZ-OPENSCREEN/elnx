from .views import RoomBookingView

urlpatterns = [
    *RoomBookingView.get_urls()
]
