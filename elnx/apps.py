from django.apps import AppConfig  # , apps
# from django.db.models.signals import post_save
# from django.dispatch import receiver
# from django.contrib.auth import get_user_model
from sxcm.apps import link_static_hook


class ElnxConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'elnx'

    # def ready(self):

    #     User = get_user_model()

    #     @receiver(post_save, sender=User)
    #     def add_default_group(sender, instance, created=False, **kwargs):
    #         if created:
    #             Group = apps.get_app_config("auth").get_model("Group")
    #             instance.groups.add(Group.objects.get(name="booking"))

    def link_static_hook(self):
        link_static_hook()
