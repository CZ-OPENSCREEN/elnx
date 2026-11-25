from collections import defaultdict

from django.contrib import admin
# from django.contrib.auth.admin import UserAdmin
from django.utils.html import format_html, format_html_join


from screenx.models import UserGroup, UserToGroup, User, Fund, ExternalID
from screenx.admin_utils import ScreenxUserActions, re_invite_action
from screenx.admin import admin_site, UserGroupInline

from .models import Device
from .forms import DeviceForm

admin_site.site_title = "ELNX admin"
admin_site.site_header = "ELNX administration"

# probably unusable in ELNX
admin_site.unregister(Fund)
# admin_site.unregister(FinancingModel)
admin_site.unregister(ExternalID)

admin_site.unregister(UserGroup)
@admin.register(UserGroup, site=admin_site)
class UserGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "short_name", "description")
    search_fields = ["name"]
    ordering = ('name',)
    exclude = ("tags", "settings", )


admin_site.unregister(User)
@admin.register(User, site=admin_site)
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
                val = format_html("<b>{}*</b>", val)
            vals.append(val)
        return format_html_join(", ", "{}", vals) or "None"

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
