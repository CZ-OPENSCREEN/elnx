from collections import defaultdict

from django.contrib import admin
# from django.contrib.auth.admin import UserAdmin
from django.contrib.auth import get_user_model  # , models as auth_models
from django.utils.safestring import mark_safe


from screenx.models import UserGroup, UserToGroup, Manufacturer, Location
from screenx.admin_utils import ScreenxUserActions, re_invite_action

from .models import Device
from .forms import DeviceForm, ManufacturerForm

from taggit.models import Tag

admin.site.unregister(Tag)
admin.site.register(Location)

User = get_user_model()


@admin.register(Manufacturer)
class ManufacturerAdmin(admin.ModelAdmin):
    form = ManufacturerForm


@admin.register(UserGroup)
class UserGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "short_name", "description")
    search_fields = ["name"]
    ordering = ('name',)
    exclude = ("settings", )


class UserGroupInline(admin.TabularInline):
    model = UserToGroup


@admin.register(User)
class UserAdmin(ScreenxUserActions):
    list_display = (
        "username", "email", "first_name", "last_name", "ldap", "my_is_staff", "is_active",
        "su", "ugrps", "user_actions"
    )
    inlines = (UserGroupInline, )

    become_user = True

    actions = [re_invite_action()]

    @admin.display(description="User groups")
    def ugrps(self, obj):
        vals = []
        for sn, pk, head in self._usergroups[obj.pk]:
            val = sn or f"ID:{pk}"
            if head:
                val = f"<b>{val}*</b>"
            vals.append(val)
        return mark_safe(", ".join(vals) or "None")

    @admin.display(description="Staff", boolean=True)
    def my_is_staff(self, obj):
        return obj.is_staff

    @admin.display(description="SU", boolean=True)
    def su(self, obj):
        return obj.is_superuser

    def get_queryset(self, request):
        groups = defaultdict(list)
        ret = super().get_queryset(request)
        for uid, sn, pk, head in UserToGroup.objects.filter(user__in=ret).values_list(
            "user__pk", "usergroup__short_name", "usergroup__pk", "head"
        ):
            groups[uid].append((sn, pk, head))
        self._usergroups = groups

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


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    form = DeviceForm
    filter_horizontal = ("groups", )
