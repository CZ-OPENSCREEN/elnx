import json
import abc
# import gzip
from collections import OrderedDict

from django.http import (
    JsonResponse, Http404
)
from django.urls import reverse
from django.db import models
from django.contrib.contenttypes import models as ctt_models
from django.contrib import messages
from django.template.response import TemplateResponse
from django import forms as django_forms
from django.core import exceptions
from django.views.decorators.cache import never_cache
from django.views.generic import TemplateView
from taggit.managers import TaggableManager
from taggit.forms import TagWidget

from django_utils.urls import path as ppath

from api.renderers import ScreenxJSONEncoder
# from screenx.forms import TagsField

from . import forms
from .export import ExportXLS, ExportCSV, ExportJSON, ExportMixin
from .filters import FilterMixin
from .utils import tag_update


class ScreenxView(abc.ABC, TemplateView):

    template_name = "base.html"

    @property
    @abc.abstractmethod
    def bundle(self):
        pass

    title = "ScreenX"

    def init_data(self):
        return {}

    @never_cache
    def get(self, req, *args, **kwargs):
        if len(req.accepted_types) == 1 and req.accepts("application/json"):
            return JsonResponse(self.init_data(), encoder=ScreenxJSONEncoder)
        return super().get(req, *args, **kwargs)

    def get_context_data(self, **kwargs):
        res = super().get_context_data(**kwargs)
        res["bundle"] = self.bundle
        res["title"] = self.title
        return res


class EditViewBase(ScreenxView):

    bundle = "edit_object"
    pk_field = "pk"
    form = None
    form_initial = None
    form_prefix = None
    app_namespace = None

    @property
    @abc.abstractmethod
    def model(self):
        return

    @property
    def title(self):
        return f"{'Edit' if self.object else 'Add'} {self.model._meta.model_name}"

    def init_data(self):
        self.form_instance = self.form(
            instance=self.object, initial=self.form_initial, prefix=self.form_prefix
        )
        form = forms.ScreenxSerializer(self.form_instance).get_result()
        return {
            "form": form,
            "objectId": getattr(self.object, self.pk_field) if self.object else None,
            "modelName": self.model._meta.verbose_name,
            "appNamespace": self.app_namespace,
            "urlCreate": reverse(f"{self.app_namespace}:add"),
            "urlEdit": reverse(f"{self.app_namespace}:edit", args=('0000', )),
            "objectLabel": str(self.object) if self.object else None,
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

    def on_success(self, pk_is_none):
        if self.request.POST.get("no_success_message"):
            return
        messages.success(
            self.request,
            f"{self.object.pk}: {str(self.object)} {'created' if pk_is_none else 'modified'}"
        )

    def get_object(self, pk):
        self.object = None
        if pk:
            try:
                self.object = self.model.objects.get(**{self.pk_field: pk})
            except self.model.DoesNotExist:
                raise Http404(f"{self.model._meta.model_name} '{pk}' does not exist")

    def get(self, req, pk=None):
        self.get_object(pk)
        return super().get(req)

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
        return form.save()

    def commit(self, obj=None):
        self.object = obj
        form = self.form(self.request.POST, instance=obj, prefix=self.form_prefix)
        self.form_instance = form
        if not self.validate_form(form):
            return False
        else:
            return self.form_valid(form)

    def post(self, req, pk=None):
        obj = None
        if pk:
            try:
                obj = self.model.objects.get(**{self.pk_field: pk})
            except self.model.DoesNotExist:
                return JsonResponse({
                    "errors": [f"{self.model._meta.model_name} {pk} does not exist"]
                }, encoder=ScreenxJSONEncoder)
        # self.object = obj
        # form = self.form(req.POST, instance=obj, prefix=self.form_prefix)
        # self.form_instance = form
        # if not self.validate_form(form):
        #     return self.form_invalid_reponse(form)
        try:
            # self.object = self.form_valid(form)
            self.object = self.commit(obj)
            self.on_success(pk is None)
            return JsonResponse({
                "url": self.success_url(self.object),
                "object": self.object.as_json(False, False),
                "status": True,
            })
        except Exception as e:
            raise
            return JsonResponse({
                "errors": [str(e)],
                "status": False,
            })


class Browse(ScreenxView, ExportMixin, FilterMixin):

    bundle = "browse"

    @abc.abstractmethod
    def model(self):
        """What model to browse"""
        pass

    @abc.abstractmethod
    def serializer(self):
        """Model REST API serialzier class"""
        pass

    # default pagination
    on_page = 20
    on_page_choices = [10, 20, 50, 100]

    # attributes for table view browse
    table_id_col = {
        "name": "id",
        "label": "ID",
        "field": "pk",
        "sortable": True,
        "align": "left",
    }

    @classmethod
    def table_fields(cls):
        """
            List of fields to be displayed in browse table:
            [
                {
                    "name": field name, mostly key in serialized object,
                    "label": filed label to be displayed in table header,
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
            res.append({
                "name": "tags",
                "label": "Tags",
                "sortable": False,
                "component": "components/browse/TagField"
            })
        return res
    table = False  # whether to use table view
    table_fields_exclude = None

    # Class for object add / edit, a child of EditViewBase
    # will be auto-generated if not set
    edit_class = None

    app_namespace = None  # used for generating URL names

    # VUE component paths realative to /src/
    row_component = "components/browse/DefaultRow"
    detail_component = "components/browse/DetailComponent"
    pre_pagination_component = None
    post_pagination_component = None
    export_component = "components/BrowseExport"
    actions_component = "components/browse/ObjectActions"
    edit_object_component = "components/forms/EditObject"

    # REST API fields to include / exclude in detail, browse and export
    browse_include = []
    browse_exclude = []
    detail_include = []
    detail_exclude = []
    export_include = []
    export_exclude = []
    export_batch_size = 1000

    filters = {}
    prefilters = []

    batch_edit_enabled = True
    add_enabled = True
    batch_extra_fields = []
    batch_exclude = []

    edit_extra_fields = []
    edit_exclude = []

    # specify fields for fulltext search. If empty, all CharFields will be taken.
    fulltext_fields = []

    # transfer ID list as fingerprint - efficient for large lists !BUT! Must be ordered by ID
    idlist_fp = True

    # add some extra links in 'Actions' menu
    actions_links = [
        # (label, href, [optional] icon name), ...
    ]

    # whether to redirect for adding new object or use embedded form
    add_redirect = False

    exports = OrderedDict([
        ("csv", ExportCSV),
        ("excel", ExportXLS),
        ("json", ExportJSON),
    ])

    icon = None
    view_title = None

    @property
    def title(self):
        return f"{self.model._meta.model_name.capitalize()} browse"

    @classmethod
    def browse_cfg(cls):
        ret = {
            "model": f"{cls.model._meta.app_label}.{cls.model._meta.model_name}",
            "modelName": cls.model._meta.model_name,
            "viewTitle": cls.view_title if cls.view_title is not None else cls.model._meta.model_name,
            "urls": {
                "idlist": reverse(f"{cls.app_namespace}:idlist"),
                "getObjects": reverse(f"api:{cls.model.__name__}-list"),
                "detail": reverse(f"{cls.app_namespace}:detail", args=("0000", )),
                "getFilters": reverse(f"{cls.app_namespace}:get-filters"),
                "filter": reverse(f"{cls.app_namespace}:filter", args=("0000",)),
                "sort": reverse(f"{cls.app_namespace}:sort", args=("0000",)),
                "export": reverse(f"{cls.app_namespace}:export"),
                "batchEdit": reverse(f"{cls.app_namespace}:batch-edit"),
                "add": reverse(f"{cls.app_namespace}:add"),
                "edit": reverse(
                    f"{cls.app_namespace}:edit", args=("0000", )
                ),
            },
            "rowComponent": cls.row_component,
            "detailComponent": cls.detail_component,
            # "browseView": getattr(cls, "browse_view"),
            "prePaginationComponent": cls.pre_pagination_component,
            "postPaginationComponent": cls.post_pagination_component,
            "exportComponent": cls.export_component,
            "actionsComponent": cls.actions_component,
            "editObjectComponent": cls.edit_object_component,
            "include": cls.browse_include,
            "exclude": cls.browse_exclude,
            "detailInclude": cls.detail_include,
            "fields": cls.model.fields(),
            "objecttype": ctt_models.ContentType.objects.get_for_model(cls.model).id,
            "prefilters": cls.prefilters,
            "addRedirect": cls.add_redirect,
            "table": cls.table,
            "tableFields": cls.table_fields() if callable(cls.table_fields) else cls.table_fields,
            "batchEdit": cls.batch_edit_enabled,
            "addObject": cls.add_enabled,
            "tableIdCol": cls.table_id_col,
            "onPage": cls.on_page,
            "onPageChoices": cls.on_page_choices,
            "tags": True if getattr(cls.model, "tags", None) else False,
            "exports": [
                {
                    "name": e.name,
                    "label": e.label,
                    "streaming": e.streaming,
                } for e in cls.exports.values()
            ] if cls.serializer else None,
            "icon": cls.icon
        }
        return ret

    @classmethod
    def init_data(cls):
        return {
            "cfg": cls.browse_cfg(),
            "actionsLinks": cls.actions_links,
            "addRedirect": cls.add_redirect,
        }

    @classmethod
    def detail_data(cls, req, pk):
        query = cls.get_object(pk)
        data = cls.serializer(
            query.first(),
            include=cls.detail_include,
            exclude=cls.detail_exclude,
        ).data

        labels = {}
        for field in cls.model._meta.fields:
            labels[field.name] = field.verbose_name or field.name

        return {
            "object": data,
            "labels": labels,
            "parameters": {k: v for k, v in req.GET.items()},
            "cfg": cls.browse_cfg(),
            # "detailComponent": cls.detail_component,
        }

    @classmethod
    def urls(cls):
        Edit = cls.get_edit_class()
        return [
            ppath("", cls.as_view(), name="browse"),
            # ppath("objects", cls.get_objects, name="get-objects"),
            ppath("idlist", cls.idlist, name="idlist"),
            ppath("filter/<str:name>", cls.filter, name="filter"),
            ppath("filters", cls.get_filters, name="get-filters"),
            ppath("sort/<str:name>", cls.sort_records, name="sort"),
            ppath("<int:pk>", cls.detail, name="detail"),
            ppath("export", cls.export, name="export"),
            ppath("batch_edit", cls.batch_edit, name="batch-edit"),
            ppath("add", Edit.as_view(), name="add"),
            ppath("<str:pk>/edit", Edit.as_view(), name="edit"),
            ppath("cfg", cls.get_cfg, name="get-cfg"),
        ]

    @classmethod
    def get_cfg(cls, req):
        return JsonResponse(cls.browse_cfg())

    @classmethod
    def add_fields_to_not_created_object(cls, data):
        return data

    @classmethod
    def get_object(cls, pk):
        if isinstance(pk, list):
            return cls.model.objects.filter(pk__in=pk)
        else:
            query = cls.model.objects.filter(pk=pk)
            if not query.count():
                raise Http404
        return query

    @classmethod
    @never_cache
    def detail(cls, req, create=False, **kwargs):
        pk = kwargs.get("pk")
        if len(req.accepted_types) == 1 and req.accepts("application/json"):
            return JsonResponse(
                cls.detail_data(req, pk)
            )

        obj = cls.get_object(kwargs["pk"]).first()

        return TemplateResponse(req, cls.template_name, {
            "bundle": "detail",
            "title": f"{obj} detail"
        })

    @classmethod
    def batch_edit_form(cls):
        return cls._edit_form(
            cls.batch_extra_fields, cls.batch_exclude,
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
        for f in cls.model._meta.fields:
            if f.primary_key or not f.editable:
                continue
            if f.name in exclude:
                continue
            fields.append(f.name)
            if isinstance(f, models.ForeignKey):
                field_classes[f.name] = forms.ModelField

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

        EditForm = type("EditForm", (django_forms.ModelForm, ), {
            "Meta": Meta,
        })

        return EditForm

    @classmethod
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
                                    tag_update(query, val["name"], not val.get("remove"))
                        elif isinstance(desc.field, models.ManyToManyField):
                            if desc.reverse:
                                accesssor = desc.field.attname
                            else:
                                accesssor = desc.field.remote_field.get_accessor_name()

                            for obj in v.get("add", []):
                                getattr(obj, accesssor).add(*query)
                            for obj in v.get("remove", []):
                                getattr(obj, accesssor).remove(*query)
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
    def sort_records(cls, req, name):
        res = cls.get_filter(name)["sort"]()
        return JsonResponse({
            "sorted": res,
        })

    @classmethod
    def get_edit_class(cls):
        if cls.edit_class:
            return cls.edit_class
        else:
            return type(
                f"Edit{cls.model._meta.model_name.capitalize()}",
                (EditViewBase, ),
                {
                    "model": cls.model,
                    "form": cls.edit_form(),
                    "app_namespace": cls.app_namespace,
                }
            )
