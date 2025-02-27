from django.apps import AppConfig


class PeopleBookingConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'screenx.people_booking'

    def ready(self):
        from screenx.views_users import user_notifications
        user_notifications.add_section("booking", "Booking")
        user_notifications.add_setting("booking", "user_booking_calendar", "User booking")
