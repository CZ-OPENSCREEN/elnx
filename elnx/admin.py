from django.contrib import admin
# from django.contrib.auth.admin import UserAdmin
from django.contrib.auth import get_user_model, models as auth_models

from .models import Device
from screenx.models import Manufacturer
from screenx.admin_utils import ScreenxUserActions

User = get_user_model()

# Register your models here.
# admin.site.register(Device)

admin.site.register(Manufacturer)
# admin.site.register(User, UserAdmin)


@admin.register(User)
class UserAdmin(ScreenxUserActions):
    list_display = ("username", "email", "first_name", "last_name", "is_staff", "user_actions")

    become_user = True
# admin.site.register(auth_models.Group, GroupAdmin)


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    pass
