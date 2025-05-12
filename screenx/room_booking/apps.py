# from django.apps import AppConfig
# from django.urls import include
from screenx.apps import ScreenxURLsAutohook


class RoomBookingConfig(ScreenxURLsAutohook):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'screenx.room_booking'
    prefix = "booking/rooms/"
    default = True
