# from django.apps import AppConfig
from screenx.apps import ScreenxURLsAutohook


class PeopleBookingConfig(ScreenxURLsAutohook):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'screenx.people_booking'
    prefix = "booking/people/"
    default = True

    def ready(self):
        super().ready()
        from screenx.views_users import user_notifications
        user_notifications.add_section("booking", "Booking")
        user_notifications.add_setting("booking", "user_booking_calendar", "User booking")
