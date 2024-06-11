from django.contrib import admin
# from django.contrib.auth.admin import UserAdmin
from django.contrib.auth import get_user_model  # , models as auth_models

# from .models import Device
from screenx.models import UserGroup, UserToGroup  # , Manufacturer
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

    def get_formset(self, request, obj=None, **kwargs):
        kwargs["fields"] = ["usergroup", "head"]
        return super().get_formset(request, obj, **kwargs)


@admin.register(User)
class UserAdmin(ScreenxUserActions):
    list_display = (
        "username", "email", "first_name", "last_name", "ldap", "my_is_staff", "is_active",
        "su", "ugrps", "user_actions"
    )
    inlines = (UserGroupInline, )

    become_user = True

    @admin.display(description="User groups")
    def ugrps(self, obj):
        vals = []
        for grp in obj.user_groups.all():
            vals.append(grp.short_name or f"ID:{grp.pk}")
        return ", ".join(vals) or "None"

    @admin.display(description="Staff", boolean=True)
    def my_is_staff(self, obj):
        return obj.is_staff

    @admin.display(description="SU", boolean=True)
    def su(self, obj):
        return obj.is_superuser

    def get_queryset(self, request):
        ret = super().get_queryset(request).prefetch_related("user_groups")
        return ret

    fieldsets = (
        (None, {'fields': ('username', 'password', 'ldap')}),
        (
            ('Personal info'),
            {'fields': ('first_name', 'last_name', 'email', 'phone_numbers', 'url')}
        ),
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
