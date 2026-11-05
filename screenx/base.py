import logging
from django.utils.functional import classproperty
import typing
from typing import Sequence, Any, NotRequired, TypedDict
from rest_framework.serializers import ModelSerializer
import json
import abc
# import gzip
from collections import OrderedDict

from django.http import (
    JsonResponse, Http404, HttpResponse, HttpRequest
)
from django.urls import reverse
from django.db import models, transaction
from django.contrib.contenttypes import models as ctt_models
from django.contrib import messages
from django.template.response import TemplateResponse
from django import forms as django_forms
from django.core import exceptions
from django.views.decorators.cache import never_cache
from django.utils.decorators import method_decorator
from django.views.generic import TemplateView
from django.utils.functional import cached_property
from django.http import HttpResponseForbidden, HttpResponseBadRequest, HttpResponseNotAllowed
from django.core.exceptions import PermissionDenied
from django.urls import path
from django.apps import apps
from django.conf import settings
from django.utils.module_loading import import_string

from screenx.utils.urls import path as ppath, user_view_permission
from taggit.managers import TaggableManager
from taggit.forms import TagWidget

from api.renderers import ScreenxJSONEncoder
# from screenx.forms import TagsField

from . import forms
from .models import UserSetting, UserToGroup
from .export import ExportFormat, ExportXLS, ExportCSV, ExportJSON, ExportMixin
from .filters import FilterMixin
from .stats import StatMixin
from .utils.db import tag_update
from .views_autocomplete import model_autocomplete_core

logger = logging.getLogger(__name__)


class ScreenxView(abc.ABC, TemplateView):

    template_name = "base.html"

    bundle = "app"

    module = None

    @property
    @abc.abstractmethod
    def app(self) -> str:
        pass

    title = "ScreenX"

    def init_provide(self):
        from .navigation import get_navigation
        user = self.request.user
        groups = []
        if not user.is_anonymous:
            for head, pk, sn, name in UserToGroup.objects.filter(user=user).values_list(
                "head", "usergroup__pk", "usergroup__short_name", "usergroup__name"
            ):
                groups.append({"id": pk, "head": head, "name": name, "short_name": sn})
        groups.sort(key=lambda g: g["name"])
        user = {
            "first_name": user.first_name,
            "last_name": user.last_name,
            "username": user.username,
            "pk": user.pk,
            "superuser": user.is_superuser,
            "staff": user.is_staff,
            "groups": groups,
            # these 2 for backwards compatibility
            "user_groups": [*map(lambda x: x["id"], groups)],
            "group2label": {
                g['id']: {"short_name": g['short_name'], "name": g['name']}
                for g in groups
            },
            "fullname": user.fullname,
        } if user and not user.is_anonymous else None

        nav = getattr(settings, 'NAVIGATION', None)
        if isinstance(nav, str):
            nav = import_string(nav)
        return {
            "user": user,
            "navigation": get_navigation(self.request, nav),
            "version": getattr(settings, "SCREENX_VERSION", None),
            "support_url": settings.SUPPORT_URL,
        }

    def init_data(self, *args, **kwargs) -> dict[str, Any]:
        module = self.module
        if not module:
            app = apps.get_containing_app_config(self.__module__)
            module = app.name if app else "screenx"
        return {
            "app": self.app,
            "module": module,
            "provide": self.init_provide()
        }

    @method_decorator(never_cache)
    def get(self, request, *args, **kwargs):
        if len(request.accepted_types) == 1 and request.accepts("application/json"):
            return JsonResponse(self.init_data(*args, **kwargs), encoder=ScreenxJSONEncoder)
        return super().get(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        res = super().get_context_data(**kwargs)
        res["bundle"] = self.bundle
        res["title"] = self.title
        return res

    @classmethod
    def method_view(cls, method: str, data_method: str | None = None):
        @never_cache
        def view(request, **kwargs):
            self = cls()
            self.request = request
            if len(request.accepted_types) == 1 and request.accepts("application/json"):
                if data_method and hasattr(self, data_method):
                    return JsonResponse(
                        getattr(self, data_method)(**kwargs)
                    )
                else:
                    return HttpResponseBadRequest("Invalid data request")
            return getattr(self, method)(**kwargs)
        return view


class EditViewBase(ScreenxView):

    # bundle = "edit_object"
    app = "edit"
    pk_field = "pk"
    module = "screenx"

    @property
    @abc.abstractmethod
    def form(self) -> type[django_forms.ModelForm]:
        raise NotImplementedError
    form_initial = None
    form_prefix = None
    app_namespace = None

    #  component uses the main template, i.e. if True, the component will be used
    #  without base template; when False, component will be mounted in #page slot of base template
    template_component = False
    wide_edit = False  # take full width of page for edit form

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.form_instance = None
        self.object = None
        self.saved = False

    @property
    @abc.abstractmethod
    def model(self) -> type[models.Model]:
        raise NotImplementedError

    @property
    def title(self):
        return f"{'Edit' if self.object else 'Add'} {self.model._meta.model_name}"

    @classmethod
    def perm_name(cls, name):
        return f"{cls.model._meta.app_label}.{name}_{cls.model._meta.model_name}"

    def get_form_instance(self, data=None):
        self.form_instance = self.form(
            data, instance=self.object,
            initial=self.form_initial, prefix=self.form_prefix
        )

    def init_data(self, *args, **kwargs):
        self.get_form_instance()
        form = forms.ScreenxSerializer(self.form_instance).get_result()
        return {
            **super().init_data(),
            "form": form,
            "objectId": getattr(self.object, self.pk_field) if self.object else None,
            "modelName": self.model._meta.verbose_name,
            "appNamespace": self.app_namespace,
            "urlCreate": reverse(f"{self.app_namespace}:add"),
            "urlEdit": reverse(f"{self.app_namespace}:edit", args=('0000', )),
            "objectLabel": str(self.object) if self.object else None,
            "templateComponent": self.template_component,
            "width": "calc(100% - 50px)" if self.wide_edit else None,
        }

    def serialize_form(self, data=None):
        return {
            "form": forms.ScreenxSerializer(
                self.form(
                    data,
                    instance=self.object,
                    initial=self.form_initial,
                    prefix=self.form_prefix,
                )
            ).get_result()
        }

    def success_url(self, obj):
        return reverse(f"{self.app_namespace}:edit", args=(getattr(obj, self.pk_field), ))

    @property
    def success_message_object_label(self):
        return f"{self.object.pk}: {str(self.object)}"

    def on_success(self, pk_is_none):
        if self.request.POST.get("no_success_message"):
            return
        messages.success(
            self.request,
            f"{self.success_message_object_label} {'created' if pk_is_none else 'modified'}"
        )

    def get_object(self, pk, raise_err=True):
        self.object = None
        if pk:
            try:
                self.object = self.model.objects.get(**{self.pk_field: pk})
            except self.model.DoesNotExist as e:
                if raise_err:
                    raise Http404(f"{self.model._meta.model_name} '{pk}' does not exist") from e

    @classmethod
    def get_permissions(cls, user):
        return {
            p: user.has_perm(cls.perm_name(p)) for p in ["add", "change"]
        }

    @cached_property
    def permissions(self):
        return self.get_permissions(self.request.user)

    def check_permission(self, pk):
        # perm = self.perm_name("change" if pk else "add")
        # if not self.request.user.has_perm(perm):
        if not self.permissions["change" if pk else "add"]:
            raise PermissionDenied()

    def get(self, req, pk=None, *args, **kwargs):
        self.check_permission(pk)
        self.get_object(pk)
        return super().get(req, *args, **kwargs)

    def validate_form(self, form):
        return form.is_valid()

    def form_invalid(self, form):
        return {
            "errors": ["Invalid form"],
            "form": forms.ScreenxSerializer(form).get_result(),
            "status": False,
        }

    def form_invalid_reponse(self, form):
        return JsonResponse(
            self.form_invalid(form),
            encoder=ScreenxJSONEncoder
        )

    def form_valid(self, form):
        self.saved = True
        return form.save()

    def commit(self, obj=None):
        self.object = obj
        self.get_form_instance(self.request.POST)
        # form = self.form(self.request.POST, instance=obj, prefix=self.form_prefix)
        # self.form_instance = form
        if not self.validate_form(self.form_instance):
            return False
        else:
            return self.form_valid(self.form_instance)

    def get_result_object(self):
        return self.object.as_json(False, False)

    def post_success_return(self):
        return {
            "url": self.success_url(self.object),
            "object": self.get_result_object(),
            "status": True,
        }

    @transaction.atomic
    def post(self, req, pk=None):
        self.check_permission(pk)
        obj = None
        self.saved = False
        if pk:
            self.get_object(pk, False)
            obj = self.object
            if not obj:
                return JsonResponse({
                    "errors": [f"{self.model._meta.model_name} {pk} does not exist"]
                }, encoder=ScreenxJSONEncoder)
        try:
            # self.object = self.form_valid(form)
            self.object = self.commit(obj)
            if self.object is False:
                return self.form_invalid_reponse(self.form_instance)

            if self.saved:
                self.on_success(pk is None)

            return JsonResponse(self.post_success_return())
        except Exception as e:
            logger.warning("Unhandled error in EditViewBase", exc_info=True)
            return JsonResponse({
                "errors": [str(e)],
                "status": False,
            })


class BrowseMeta(type(ScreenxView), type):

    def __init__(cls, name, bases, attrs):
        cls._hooks = {
            "browseTable": [],
            "browseTile": [],
            "detail": [],
            "filterType": {},
        }
        cls._hook_include = {
            "browse": [],
            "detail": [],
            "export": [],
        }


BrowseTableFieldDict = TypedDict("BrowseTableFieldDict", {
    "name": str,
    "label": str,
    "field": NotRequired[str],
    "component": NotRequired[str],
    "componentAttrs": NotRequired[dict[str, Any]],
    "tooltip": NotRequired[str],
    "sortable": NotRequired[bool],
    "align": NotRequired[str],
})


class Browse(ScreenxView, ExportMixin, FilterMixin, StatMixin, metaclass=BrowseMeta):

    app = "browse"

    # alternative urls for getting objects
    # default is api:[model-name]-list
    objectListUrl = None

    wide_edit = False  # take full width of page for edit form when using autocreated Edit

    @property
    @abc.abstractmethod
    def model(self) -> type[models.Model]:
        """What model to browse"""

    @property
    @abc.abstractmethod
    def serializer(self) -> type[ModelSerializer]:
        """Model REST API serializer class"""

    @classmethod
    def perm_name(cls, name):
        return f"{cls.model._meta.app_label}.{name}_{cls.model._meta.model_name}"

    urls_secured = True

    # default pagination
    on_page = 15
    on_page_choices = [10, 15, 20, 50, 100]

    # attributes for table view browse
    table_id_col: BrowseTableFieldDict = {
        "name": "id",
        "label": "ID",
        "field": "pk",
        "sortable": True,
        "align": "left",
    }

    tags_field: BrowseTableFieldDict = {
        "name": "tags",
        "label": "Tags",
        "sortable": False,
        "component": "TagField"
    }

    @classproperty
    def table_fields(cls) -> Sequence[BrowseTableFieldDict | str]:
        """
            List of fields to be displayed in browse table:
            [
                {
                    "name": field name, mostly key in serialized object,
                    "label": field label to be displayed in table header,
                    "sortable": boolean
                }
            ]
        """
        res = []
        exclude = set(cls.table_fields_exclude or [])
        include = (
            models.CharField, models.TextField, models.IntegerField,
            models.FloatField, models.DateTimeField
        )
        for field in cls.model._meta.fields:
            # if field.primary_key:  # will be added by default
            #     continue
            if field.name == cls.table_id_col["name"]:  # will be added by default
                continue
            if field.name in exclude:
                continue
            if isinstance(field, include):
                res.append(field.name)

        if hasattr(cls.model, 'tags'):
            res.append(cls.tags_field)
        return res
    view_switch = True  # allow switch view in browse between table / tiles
    table = False  # whether to use table view by default
    table_fields_exclude = None
    table_actions_position = True  # True = first item; False = last item

    # Class for object add / edit, a child of EditViewBase
    # will be auto-generated if not set
    edit_class: type[EditViewBase] | None = None

    app_namespace = None  # used for generating URL names

    # REST API fields to include / exclude in detail, browse and export
    browse_include = []
    browse_exclude = []
    detail_include = []
    detail_exclude = []
    export_include = []
    export_exclude = []

    filters = {}
    prefilters = []

    add_enabled = True
    edit_enabled = True
    expand_enabled = True
    tags_enabled = True
    edit_extra_fields = []
    edit_exclude = []

    batch_edit_enabled = True
    batch_extra_fields = []
    batch_exclude = []

    # specify fields for fulltext search. If empty, all CharFields will be taken.
    fulltext_fields = []

    # transfer ID list as fingerprint - efficient for large lists !BUT! Must be ordered by ID
    idlist_fp = True

    # reverse record order by default
    latest_first = True

    # add some extra links in 'Actions' menu
    actions_links = [
        # (
        #     label,
        #     href or dict {
        #         name: 'some name',
        #         permission [optional]: lambda user: user.can_view()
        #     },
        #     [optional] icon name
        # ), ...
    ]
    # hides actions menu if custom action cpomonent is used and no actions are available
    actions_empty_hide = True

    # whether to redirect for adding new object or use embedded form
    add_redirect = False

    # by default taken from model
    viewset_name = None

    # add object ID in detail page title
    id_detail_title = False

    exports: OrderedDict[str, type[ExportFormat]] = OrderedDict([
        ("csv", ExportCSV),
        ("excel", ExportXLS),
        ("json", ExportJSON),
    ])

    icon = None
    view_title = None
    detail_title = None

    @classmethod
    def hook(cls, type, module, component, props=None):
        """
        Hook custom component to detail or browse view, usually from app
        that depends on this one

        hooked component should reside in @screenx/{module}/browse/hooks/{component}.vue
        """
        if type == "filterType":
            if not props or "name" not in props or not props["name"]:
                raise Exception("'name' prop must be specified for filter type hook")
            cls._hooks[type][props["name"]] = {
                **(props or {}),
                "module": module, "component": component,
            }
        else:
            cls._hooks[type].append({
                **(props or {}),
                "module": module, "component": component,
            })

    @classmethod
    def hook_include(cls, type, field):
        cls._hook_include[type].append(field)

    @classmethod
    def process_url(cls, url, view, name, kwargs, dpath):
        """Custom process view urls, return path or None to fallback to default"""
        return None

    @property
    def title(self):
        return f"{self.model._meta.model_name.capitalize()} browse"

    @classmethod
    def get_permissions(cls, user):
        return {
            p: user.has_perm(cls.perm_name(p)) for p in ["add", "change", "view"]
        }

    @cached_property
    def permissions(self):
        return self.get_permissions(self.request.user)

    def get(self, request, *args, **kwargs):
        ret = super().get(request)
        if self.urls_secured and not self.permissions["view"]:
            return HttpResponseForbidden(
                f"You don't have permission to view {self.model._meta.model_name}"
            )
        return ret

    def get_prefilters(self):
        return self.prefilters

    def browse_cfg(self):
        browse_setings = {}
        if not self.request.user.is_anonymous:
            try:
                browse_setings = UserSetting.objects.values_list("settings", flat=True).get(
                    key=f"browse.{self.app_namespace}", user=self.request.user,
                )
            except UserSetting.DoesNotExist:
                pass

        wide_edit = self.edit_class.wide_edit if self.edit_class else self.wide_edit

        olu = self.objectListUrl
        if olu is None:
            olu = f"api:{self.viewset_name or self.model.__name__}-list"
        ret = {
            "module": self.model._meta.app_label,
            "model": f"{self.model._meta.app_label}.{self.model._meta.model_name}",
            "modelName": self.model._meta.model_name,
            "viewTitle": (
                self.view_title if self.view_title is not None else self.model._meta.model_name
            ),
            "appNamespace": self.app_namespace,
            "urls": {
                "idlist": reverse(f"{self.app_namespace}:idlist"),
                "getObjects": reverse(olu),
                "detail": reverse(f"{self.app_namespace}:detail", args=("0000", )),
                "getFilters": reverse(f"{self.app_namespace}:get-filters"),
                "getStats": reverse(f"{self.app_namespace}:get-stats"),
                "filter": reverse(f"{self.app_namespace}:filter", args=("0000",)),
                "sort": reverse(f"{self.app_namespace}:sort", args=("0000",)),
                "export": reverse(f"{self.app_namespace}:export"),
                "batchEdit": reverse(f"{self.app_namespace}:batch-edit"),
                "add": reverse(f"{self.app_namespace}:add"),
                "edit": reverse(
                    f"{self.app_namespace}:edit", args=("0000", )
                ),
                "saveCustomFilter": reverse(
                    f"{self.app_namespace}:save-custom-filter"
                ),
                "deleteCustomFilter": reverse(
                    f"{self.app_namespace}:delete-custom-filter"
                ),
                "browse": reverse(f"{self.app_namespace}:browse"),
            },
            "include": [*self.browse_include, *self._hook_include["browse"]],
            "exclude": self.browse_exclude,
            "detailInclude": self.detail_include,
            "fields": self.model.fields(),
            "objecttype": ctt_models.ContentType.objects.get_for_model(self.model).id,
            "prefilters": self.get_prefilters(),
            "latestFirst": self.latest_first,
            "addRedirect": self.add_redirect,
            "view_switch": self.view_switch,
            "table": {
                "default": self.table,
                "fields": [
                    field for field
                    in (
                        self.table_fields
                    )
                    if field
                ],
                "actionsPosition": self.table_actions_position,
                "idCol": self.table_id_col,
            },
            # "table": self.table,
            # "tableFields": (
            #     self.table_fields() if callable(self.table_fields) else self.table_fields
            # ),
            "batchEdit": self.batch_edit_enabled,
            "addObject": self.add_enabled,
            "editObject": self.edit_enabled,
            "expandObject": self.expand_enabled,
            # "tableIdCol": self.table_id_col,
            "onPage": self.on_page,
            "onPageChoices": self.on_page_choices,
            "tags": bool(getattr(self.model, "tags", None) and self.tags_enabled),
            "exports": [
                # {
                #     "name": e.name,
                #     "label": e.label,
                #     "streaming": e.streaming,
                #     "async": e.async_export,
                # }
                e.serialize() for e in self.exports.values()
            ] if self.serializer else None,
            "icon": self.icon,
            "permissions": self.permissions,
            "settings": browse_setings,
            "statEnabled": self.stat_enabled,
            "actionsEmptyHide": self.actions_empty_hide,
            "wideEdit": wide_edit,
            "hooks": self._hooks,
        }
        return ret

    @property
    def _actions_links(self):
        res = []
        user = self.request.user
        for lnk in self.actions_links:
            if isinstance(lnk[1], dict):
                if lnk[1].get("permission", lambda u: True)(user):
                    llnk = list(lnk)
                    llnk[1] = lnk[1].get("name")
                    res.append(tuple(llnk))
            else:
                if user_view_permission(user, lnk[1]):
                    res.append(lnk)
        return res

    def init_data(self, *args, **kwargs):
        return {
            **super().init_data(),
            "cfg": self.browse_cfg(),
            "actionsLinks": self._actions_links,
            "addRedirect": self.add_redirect,
            "module": "screenx",
        }

    def detail_data(self, pk, **kwargs):
        query = self.get_object(pk)
        data = self.serializer(
            query.first(),
            include=(*self.detail_include, *self._hook_include["detail"]),
            exclude=self.detail_exclude,
        ).data

        labels = {}
        for field in self.model._meta.fields:
            labels[field.name] = field.verbose_name or field.name

        return {
            "object": data,
            "labels": labels,
            "parameters": {k: v for k, v in self.request.GET.items()},
            "cfg": self.browse_cfg(),
            "app": "detail",
            "provide": self.init_provide(),
            # "detailComponent": cls.detail_component,
        }

    @classmethod
    def urls(cls):
        Edit = cls.get_edit_class()
        upath = ppath if cls.urls_secured else path
        view_perm = {}
        if cls.urls_secured:
            view_perm = {"perm": cls.perm_name("view")}

        ret = []
        for url, view, name, kwargs in [
            ("", cls.as_view(), "browse", view_perm),
            ("idlist", cls.idlist, "idlist", None),
            ("filter/<str:name>", cls.filter, "filter", None),
            ("filters", cls.get_filters, "get-filters", None),
            ("stats", cls.get_stats, "get-stats", None),
            ("sort/<str:name>", cls.sort_records, "sort", None),
            ("<int:pk>", cls.method_view("detail", "detail_data"), "detail", view_perm),
            ("export", cls.method_view("export"), "export", None),
            ("batch_edit", cls.batch_edit, "batch-edit", None),
            ("add", Edit.as_view(), "add", {"perm": cls.perm_name("add")}),
            ("<str:pk>/edit", Edit.as_view(), "edit", {"perm": cls.perm_name("change")}),
            ("cfg", cls.method_view("get_cfg"), "get-cfg", None),
            ("save_settings", cls.save_settings, "save-settings", None),
            ("data/<str:name>", cls.get_full_data, "get-full-data", None),
            ("options/<str:name>", cls.get_full_options_sets, "get-options-sets", None),
            ("saveCustomFilter", cls.save_custom_filter, "save-custom-filter", None),
            ("deleteCustomFilter", cls.delete_custom_filter, "delete-custom-filter", None),
            ("filter-attributes/<str:name>", cls.filter_attributes, "filter-attributes", None),
            ("prop-details/<str:name>", cls.prop_details, "prop-details", None),
        ]:

            dpath = ppath if name in {'add', 'edit'} else upath
            res = cls.process_url(url, view, name, kwargs, dpath)
            if res is None:
                res = dpath(url, view, name=name, **(kwargs or {}))
            ret.append(res)

        return ret
        # return [
        #     upath(
        #         "", cls.as_view(), name="browse",
        #         **view_perm
        #     ),
        #     # upath("objects", cls.get_objects, name="get-objects"),
        #     upath("idlist", cls.idlist, name="idlist"),
        #     upath("filter/<str:name>", cls.filter, name="filter"),
        #     upath("filters", cls.get_filters, name="get-filters"),
        #     upath("stats", cls.get_stats, name="get-stats"),
        #     upath("sort/<str:name>", cls.sort_records, name="sort"),
        #     upath(
        #         "<int:pk>", cls.method_view("detail", "detail_data"), name="detail",
        #         **view_perm,
        #     ),
        #     upath("export", cls.method_view("export"), name="export"),
        #     upath("batch_edit", cls.batch_edit, name="batch-edit"),
        #     ppath("add", Edit.as_view(), perm=cls.perm_name("add"), name="add"),
        #     ppath("<str:pk>/edit", Edit.as_view(), perm=cls.perm_name("change"), name="edit"),
        #     upath("cfg", cls.method_view("get_cfg"), name="get-cfg"),
        #     upath("save_settings", cls.save_settings, name="save-settings"),
        #     upath("data/<str:name>", cls.get_full_data, name="get-full-data"),
        #     upath("options/<str:name>", cls.get_full_options_sets, name="get-options-sets"),
        #     upath("saveCustomFilter", cls.save_custom_filter, name="save-custom-filter"),
        #     upath("deleteCustomFilter", cls.delete_custom_filter, name="delete-custom-filter"),
        # ]

    def get_cfg(self):
        return JsonResponse(self.browse_cfg())

    # @classmethod
    # def add_fields_to_not_created_object(cls, data):
    #     return data

    def get_object(self, pk):
        if isinstance(pk, list):
            return self.model.objects.filter(pk__in=pk)
        else:
            query = self.model.objects.filter(pk=pk)
            if not query.count():
                raise Http404
        return query

    def detail(self, pk):
        obj = self.get_object(pk).first()
        self.object = obj
        dt = self.detail_title
        if dt is None:
            dt = f"""{f"{obj.pk}: " if self.id_detail_title else ""}{obj} detail"""
        assert self.template_name is not None
        return TemplateResponse(self.request, self.template_name, {
            "bundle": "app",
            "title": dt,
        })

    @classmethod
    def batch_edit_form(cls):
        return cls._edit_form(
            cls.batch_extra_fields, cls.batch_exclude,
            # forms.ModelMultipleField,
            forms.BatchModelMultipleField,
            django_forms.JSONField
        )

    @classmethod
    def edit_form(cls):
        return cls._edit_form(cls.edit_extra_fields, cls.edit_exclude)

    @classmethod
    def _edit_form(
        cls, extra_fields=None, exclude=None, m2m_field=forms.ModelMultipleField, tag_field=None
    ):
        fields = [*(extra_fields or [])]
        widgets = {}
        field_classes = {}
        exclude = set(exclude or [])
        bfs = []
        for f in cls.model._meta.fields:
            if f.primary_key or not f.editable:
                continue
            if f.name in exclude:
                continue
            fields.append(f.name)
            if isinstance(f, models.ForeignKey):
                field_classes[f.name] = forms.ModelField
            elif isinstance(f, models.BooleanField):
                bfs.append(f.name)

        for m2m in cls.model._meta.many_to_many:
            if m2m.name not in exclude:
                fields.append(m2m.name)
                if isinstance(m2m, TaggableManager):
                    if tag_field:
                        field_classes[m2m.name] = tag_field
                        widgets[m2m.name] = TagWidget
                    continue
                field_classes[m2m.name] = m2m_field
        Meta = type("Meta", (), {
            "model": cls.model,
            "fields": fields,
            "field_classes": field_classes,
            "widgets": widgets,
        })

        false_values = {"off", "0", "false"}

        def clean_checkbox(name):
            def ret(self):
                value = self.data.get(name)
                return bool(value) and str(value).lower() not in false_values
            return ret

        body = {
            "Meta": Meta,
        }
        for bf in bfs:
            body[f"clean_{bf}"] = clean_checkbox(bf)

        EditForm = type("EditForm", (django_forms.ModelForm, ), body)

        return EditForm

    @classmethod
    @transaction.atomic
    def batch_edit(cls, req):
        Form = cls.batch_edit_form()
        for f in Form.base_fields.values():
            f.required = False
        if req.method == "POST":
            form = Form(req.POST)
            pks = json.loads(req.POST["pks"])
            query = cls.model.objects.filter(pk__in=pks)
            if form.is_valid():
                form_fields = set(Form.base_fields.keys())
                set_fields = set()
                for k in req.POST.keys():
                    if k in form_fields:
                        set_fields.add(k)

                update = {}
                for k, v in form.cleaned_data.items():
                    if k in set_fields:
                        desc = getattr(cls.model, k)  # M2M descriptor
                        # if isinstance(cls.model, TaggableManager):
                        if k == "tags":
                            if v:
                                for val in v:
                                    tag_update(query, val["name"], add=not val.get("remove"))
                        elif isinstance(desc.field, models.ManyToManyField):
                            if desc.reverse:
                                accessor = desc.field.attname
                            else:
                                accessor = desc.field.remote_field.get_accessor_name()

                            for obj in v.get("add", []):
                                getattr(obj, accessor).add(*query)
                            for obj in v.get("remove", []):
                                getattr(obj, accessor).remove(*query)
                        else:
                            update[k] = v
                query.update(**update)
                return JsonResponse({
                    "status": True,
                })
            else:
                return JsonResponse({
                    "form": forms.ScreenxSerializer(form).get_result(),
                    "status": False,
                })
        else:
            form = forms.ScreenxSerializer(Form()).get_result()
            for n, f in form["fields"].items():
                try:
                    field = cls.model._meta.get_field(n)
                    f["null"] = field.null
                except exceptions.FieldDoesNotExist:
                    f["null"] = False
            return JsonResponse({
                "form": form,
            }, encoder=ScreenxJSONEncoder)

    @classmethod
    def sort_records(cls, req: HttpRequest, name: str) -> HttpResponse:
        req_body = {} if req.method == "GET" else json.loads(req.body)
        f = cls.get_filter(name)
        if "sort" in f:
            res = list(f["sort"](**req_body.get("filter", {})))
        else:
            res = None
        return JsonResponse({
            "sorted": res,
        })

    @classmethod
    def get_edit_class(cls) -> type[EditViewBase]:
        if not cls.edit_class:
            cls.edit_class = type(
                f"Edit{cls.model._meta.model_name.capitalize()}",
                (EditViewBase, ),
                {
                    "model": cls.model,
                    "form": cls.edit_form(),
                    "app_namespace": cls.app_namespace,
                    "wide_edit": cls.wide_edit,
                    "get_permissions": cls.get_permissions,
                }
            )
        return cls.edit_class

    @classmethod
    def save_settings(cls, req):
        if req.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        settings = json.loads(req.POST["settings"])
        req.session[f"browse.{cls.app_namespace}.settings"] = settings
        return JsonResponse({
            "status": True
        })

    @classmethod
    def get_full_data(cls, req, name):
        ids = cls.get_ids()
        data = {d["pk"]: d[name] for d in cls.model.objects.filter(pk__in=ids).values("pk", name)}
        return JsonResponse({"data": [data[pk] for pk in ids]})

    @classmethod
    def get_full_options_sets(cls, req, name):
        """
        Return FK filter choices with result IDs
        """
        field = cls.model._meta.get_field(name)
        res = []
        if isinstance(field, models.ForeignKey):
            rel_model = field.related_model
            opts, _count = model_autocomplete_core(req.user, rel_model, query="__GET__", max_length=False)
            assert opts is not None
            # all_ids = cls.get_ids()
            for opt in opts:
                ids = cls.filter_fk(name, opt["pk"])
                res.append({
                    "ids": list(ids),
                    "label": opt["_label"],
                    "value": opt["pk"],
                })
        elif isinstance(field, models.BooleanField):
            data = {}
            for d in cls.model.objects.all().values_list(field.name, "id"):
                if d[0] in data:
                    data[d[0]]["ids"].append(d[1])
                else:
                    data[d[0]] = {
                        "ids": [d[1]],
                        "label": str(d[0]),
                        "value": str(d[0]),
                    }
            res.extend(data.values())
        return JsonResponse({"options": res})
