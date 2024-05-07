from django.contrib import admin
# from django.contrib.auth.admin import UserAdmin
from django.contrib.auth import get_user_model, models as auth_models

from .models import Device
from screenx.models import Manufacturer, UserGroup, UserToGroup
from screenx.admin_utils import ScreenxUserActions

from taggit.models import Tag

admin.site.unregister(Tag)

User = get_user_model()

# Register your models here.
# admin.site.register(Device)

# admin.site.register(Manufacturer)
# admin.site.register(User, UserAdmin)

@admin.register(UserGroup)
class UserGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "short_name", "description")
    search_fields = ["name"]
    ordering = ('name',)

class UserGroupInline(admin.TabularInline):
    model = UserToGroup

@admin.register(User)
class UserAdmin(ScreenxUserActions):
    list_display = ("username", "email", "first_name", "last_name", "ldap", "is_staff", "user_actions")
    inlines = (UserGroupInline, )

    become_user = True

    fieldsets = (
        (None, {'fields': ('username', 'password', 'ldap')}),
        (('Personal info'), {'fields': ('first_name', 'last_name', 'email', 'phone_numbers', 'url')}),
        # (('Organizations'), {'fields': ('organizations',)}),
        (('Permissions'), {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        (('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )

# admin.site.register(auth_models.Group, GroupAdmin)


# @admin.register(Device)
# class DeviceAdmin(admin.ModelAdmin):
#     pass
