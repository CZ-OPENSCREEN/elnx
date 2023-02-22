from django_utils.urls import path

from . import views

app_name = "booking"

urlpatterns = [
    path("", views.BookingView.as_view(), perm="sxbooking.view_devicebooking", name="calendar"),
    path("devices", views.get_devices, name="devices"),
    path("actions", views.BookingActions.as_view(), name="actions"),
    path("actions/<int:booking_id>", views.BookingActions.as_view(), name="actions"),
    path("actions/<str:key>", views.BookingActions.as_view(), name="actions"),
    path("user_bookings/<int:user_id>", views.user_bookings, name="user-bookings"),
]
