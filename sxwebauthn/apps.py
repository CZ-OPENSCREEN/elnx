from django.apps import AppConfig


class SXWebauthnConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'sxwebauthn'

    def ready(self):
        # from sxwebauthn import models as wmodels
        from screenx.views_users import user_settings
        # from django_utils.middleware import get_current_request

        user_settings.add_section("webauthn", "Webauthn devices")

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
