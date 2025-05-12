# from django_utils.urls import path as ppath
from .views import RoomBookingView

urlpatterns = [
    *RoomBookingView.get_urls()
]
