# from django.apps import AppConfig
from screenx.apps import ScreenxURLsAutohook


class SXWebauthnConfig(ScreenxURLsAutohook):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'sxwebauthn'
    default = True
    prefix = "webauthn/"
    secure_urls = False

    def ready(self):
        super().ready()
        # from sxwebauthn import models as wmodels
        from screenx.views_users import user_settings, register_login_option
        # from django_utils.middleware import get_current_request
        register_login_option("sxwebauthn", "webauthn", "Passkey authentication")

        user_settings.add_section("webauthn", "Passkey devices")

        def webauthn(user):
            def function(settings):
                # devices = [
                #     {"name": d.name, "created": d.created_at, "id": d.id}
                #     for d in wmodels.WebAuthDevice.objects.filter(user=user)
                # ]
                return {
                    "component": {"module": "sxwebauthn", "name": "register"},
                    "props": {
                        # "devices": devices,
                        # "thisDeviceId": get_current_request().session.get("webauth_device_id")
                    }, "name": "webauthn",
                }
            return function
        user_settings.add_dynamic_setting("webauthn", webauthn)
