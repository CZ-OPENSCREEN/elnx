# from django_utils.urls import path as ppath
from .views import PeopleBookingView

urlpatterns = [
    *PeopleBookingView.get_urls()
]
