from django.contrib import admin
# from django.contrib.auth.admin import UserAdmin
from django.contrib.auth import get_user_model, models as auth_models

from .models import Device
from screenx.models import Manufacturer, UserGroup, UserToGroup
from screenx.admin_utils import ScreenxUserActions

User = get_user_model()

# Register your models here.
# admin.site.register(Device)

admin.site.register(Manufacturer)
admin.site.register(UserGroup)
# admin.site.register(User, UserAdmin)


class UserGroupInline(admin.TabularInline):
    model = UserToGroup


@admin.register(User)
class UserAdmin(ScreenxUserActions):
    list_display = ("username", "email", "first_name", "last_name", "is_staff", "user_actions")
    inlines = (UserGroupInline, )

    become_user = True
# admin.site.register(auth_models.Group, GroupAdmin)


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    pass
