from urllib.parse import quote as urlquote
from django.contrib.auth import models as auth_models
from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin  # , UserAdmin
# from django.utils.html import format_html
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.http import HttpRequest, HttpResponseRedirect
from django.utils.decorators import method_decorator
from django.utils.translation import gettext_lazy as _
from django.apps import apps
from django.db.models import Count

# from django.urls import path
# from django.urls import reverse

from . import models
from . import forms
from .admin_utils import ScreenxUserActions, re_invite_action

TokenAdmin = Token = None
if apps.is_installed("rest_framework.authtoken"):
    from rest_framework.authtoken.admin import TokenAdmin
    from rest_framework.authtoken.models import Token


class ScreenxAdminSite(admin.AdminSite):
    site_title = 'ScreenX admin'

    site_header = 'ScreenX administration'

    index_title = ''

    @method_decorator(never_cache)
    def login(self, request: HttpRequest, extra_context=None):
        # login to ScreenX login view
        if (next := request.GET.get("next")):
            return HttpResponseRedirect(f"{reverse('login')}?next={urlquote(next)}")
        return HttpResponseRedirect(reverse('login'))


admin_site = ScreenxAdminSite()

admin_site.register(models.Organization)
admin_site.register(models.Event)
admin_site.register(models.Location)
admin_site.register(models.ProjectType)
admin_site.register(models.ProjectStatus)
admin_site.register(models.FinancingModel)
admin_site.register(models.Fund)
admin_site.register(models.ExternalID)
admin_site.register(models.ProjectRole)
# admin_site.register(models.UserGroup)
admin_site.register(auth_models.Group, GroupAdmin)
#admin_site.register(LinkableContentType)
#admin_site.register(TemplateableContentType)


# class LinkableContentInline(admin.TabularInline):
#     model = LinkableContentType
#     extra = 1
#
#
# class TemplateableContentInline(admin.TabularInline):
#     model = TemplateableContentType
#     extra = 1


class UserGroupInline(admin.TabularInline):
    model = models.UserToGroup
    autocomplete_fields = ["user"]


@admin.register(models.UserGroup, site=admin_site)
class UserGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "short_name", "user_count", "description")
    search_fields = ["name"]
    ordering = ('name',)
    exclude = ["tags", "settings"]
    inlines = (UserGroupInline,)

    @admin.display(description="Users")
    def user_count(self, obj):
        return obj.user_count

    def get_queryset(self, request):
        return super().get_queryset(request) \
                .annotate(user_count=Count('user'))


if apps.is_installed("rest_framework.authtoken"):
    TokenAdmin.raw_id_fields = ['user']
    admin_site.register(Token, TokenAdmin)


# def become_user(req, username):
#     ausr = authenticate(req, username=username)
#     if ausr:
#         login(req, ausr)
#     return HttpResponseRedirect("/")

class ProjectRoleInline(admin.TabularInline):
    model = models.ProjectRole
    extra = 1


@admin.register(models.Project, site=admin_site)
class ProjectAdmin(admin.ModelAdmin):
    list_filter = ('created', )
    model = models.Project
    inlines = (ProjectRoleInline, )


@admin.register(models.User, site=admin_site)
class ScreenxUserAdmin(ScreenxUserActions):
    # auth.forms.UserChangeForm uses auth.User so we should use our UserForm
    form = forms.UserChangeForm
    become_user = True

    list_display = (
        'username', 'email', 'first_name', 'last_name', 'is_staff',
        'is_active', 'get_organizations', 'user_actions', 'last_login'
    )

    inlines = (UserGroupInline, )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.prefetch_related('organizations')

    def get_organizations(self, obj: models.User):
        return ", ".join([str(o) for o in obj.organizations.all()])

    actions = [re_invite_action()]

    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (_('Personal info'), {
            'fields': ('first_name', 'last_name', 'email', 'phone_numbers', 'url', 'orcid')
        }),
        (_('Organizations'), {'fields': ('organizations',)}),
        (_('Permissions'), {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
        }),
        (_('Important dates'), {'fields': ('last_login', 'date_joined')}),
    )

    # def user_actions(self, obj):
    #     return format_html(
    #         f"""<a class='button' href="{reverse("admin:become_user", args=(obj.username,))}">
    #             Become
    #         </a>""",
    #     )
    # user_actions.short_description = "Actions"

    # def get_urls(self):
    #     return [
    #         path(
    #             'become_user/<str:username>', become_user, name="become_user"
    #         ), *super().get_urls()
    #     ]

@admin.register(models.Manufacturer, site=admin_site)
class ManufacturerAdmin(admin.ModelAdmin):
    form = forms.ManufacturerForm

