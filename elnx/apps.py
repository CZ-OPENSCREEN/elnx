import django.db.models
from django.apps import AppConfig  # , apps
from django.dispatch import receiver

# from django.db.models.signals import post_save
# from django.dispatch import receiver
# from django.contrib.auth import get_user_model

class ElnxConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'elnx'
    default = True

    def ready(self):
        from screenx.management.commands.init_prod_db import on_db_init
        from screenx.utils_settings import register_group_settings
        register_group_settings(
            "deviceManage", "Devices", "sym_o_computer", "elnx", "deviceManage"
        )

        @receiver(on_db_init)
        def dbinit_elnx_group(sender, **kwargs):
            # import screenx.absence.models
            from django.contrib.auth.models import Group, Permission
            import elnx.models
            import screenx.event_calendar.models
            import screenx.models
            import screenx.people_booking.models
            import screenx.room_booking.models
            import sxmetadata.models
            def get_perms(model: type[django.db.models.Model], *perms: str):
                mname = model._meta.model_name
                app = model._meta.app_label
                codenames = [f"{perm}_{mname}" for perm in perms]

                result = list(Permission.objects.filter(content_type__app_label=app,
                                                        content_type__model=mname,
                                                        codename__in=codenames))
                assert len(result) == len(perms), f"Permissions {app}.{mname} {perms} not found"
                return result

            group = Group.objects.create(name="elnx")
            # group.permissions.add(*get_perms(screenx.absence.models.Absence, "add", "view"))
            group.permissions.add(*get_perms(elnx.models.DeviceBooking, "add", "view"))
            group.permissions.add(*get_perms(screenx.event_calendar.models.Event, "add", "view"))
            group.permissions.add(*get_perms(screenx.people_booking.models.PeopleBooking, "add", "view"))
            group.permissions.add(*get_perms(screenx.room_booking.models.RoomBooking, "add", "view"))
            group.permissions.add(*get_perms(screenx.models.Project, "add", "view", "change", "delete"))
            group.permissions.add(*get_perms(screenx.models.User, "view"))
            group.permissions.add(*get_perms(sxmetadata.models.MetadataTemplate, "view", "add", "change"))

    #     User = get_user_model()

    #     @receiver(post_save, sender=User)
    #     def add_default_group(sender, instance, created=False, **kwargs):
    #         if created:
    #             Group = apps.get_app_config("auth").get_model("Group")
    #             instance.groups.add(Group.objects.get(name="booking"))
