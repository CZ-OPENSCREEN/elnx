import json
import os
import tempfile
import abc
import shutil
import io
# import gzip
from collections import OrderedDict

from django.http import (
    JsonResponse, HttpResponse, Http404, HttpResponseBadRequest
)
from django.views.generic import TemplateView, UpdateView, View
from django.urls import reverse, reverse_lazy  # , path
from django.db import models
from django.contrib.auth import authenticate, logout, login
from django.contrib.auth import get_user_model
from django.contrib.messages import success as msgs
from django.contrib.contenttypes import models as ctt_models
from django.template.response import TemplateResponse
from django import forms as django_forms
from django.core import exceptions
from django.urls.exceptions import NoReverseMatch
from django.apps import apps
from django.conf import settings
from django.http.multipartparser import MultiPartParser

from django_utils.urls import path as ppath

from api.renderers import ScreenxJSONEncoder

from . import forms, models as screenx_models
from .export import ExportXLS, ExportCSV, ExportJSON, ExportMixin
from .filters import FilterMixin
from .edit import EditViewBase
from .utils import dumps


User = get_user_model()


class Login(View):

    def post(self, req):
        username = req.POST["username"]
        password = req.POST["password"]
        user = authenticate(req, username=username, password=password)
        if user:
            login(req, user)
        return JsonResponse({
            "result": user is not None,
        })

    def get(self, req):
        logout(req)
        return JsonResponse({
            "result": True,
        })


class Browse(TemplateView, abc.ABC, ExportMixin, FilterMixin):

    template_name = "base.html"
    bundle = "browse"

    @abc.abstractmethod
    def model(self):
        pass

    @abc.abstractmethod
    def serializer(self):
        pass

    edit_class = None

    app_namespace = None
    row_component = "Default"
    detail_component = "DetailComponent"
    pre_pagination_component = None
    post_pagination_component = None

    browse_include = []
    browse_exclude = []
    detail_include = []
    detail_exclude = []

    export_include = []
    export_exclude = []
    export_batch_size = 1000

    filters = {}
    prefilters = []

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
        # (label, href), ...
    ]

    # whether to redirect for adding new object or use embedded form
    add_redirect = False

    exports = OrderedDict([
        ("csv", ExportCSV),
        ("excel", ExportXLS),
        ("json", ExportJSON),
    ])

    def get(self, req, *args, **kwargs):
        if len(req.accepted_types) == 1 and req.accepts("application/json"):
            return JsonResponse(self.browse_data())
        return super().get(req, *args, **kwargs)

    @classmethod
    def browse_cfg(cls):
        return {
            "model": cls.model._meta.model_name,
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
            "include": cls.browse_include,
            "exclude": cls.browse_exclude,
            "detailInclude": cls.detail_include,
            "fields": cls.model.fields(),
            "objecttype": ctt_models.ContentType.objects.get_for_model(cls.model).id,
            "prefilters": cls.prefilters,
            "addRedirect": cls.add_redirect,
            "exports": [
                {
                    "name": e.name,
                    "label": e.label,
                    "streaming": e.streaming,
                } for e in cls.exports.values()
            ] if cls.serializer else None
        }

    # @classmethod
    # def default_context(cls):
    #     # context = {
    #     #     "bundle": cls.bundle,
    #     #     "js_data": {
    #     #         "browseCfg": dumps(cls.browse_cfg()),
    #     #         "actionsLinks": dumps(cls.actions_links),
    #     #         "addRedirect": dumps(cls.add_redirect),
    #     #     },
    #     #     "urls": {
    #     #         "attachment": reverse("get-attachment", args=("0000",)),
    #     #         "add": reverse(f"{cls.app_namespace}:add"),
    #     #         "edit": reverse(f"{cls.app_namespace}:edit", kwargs={'pk': '0000'}),
    #     #     },
    #     #     "title": f"{cls.model._meta.model_name.capitalize()} browse",
    #     # }
    #     # return context
    #     return {
    #         "bundle": cls.bundle,
    #         "title": f"{cls.model._meta.model_name.capitalize()} browse",
    #     }

    def get_context_data(self, **kwargs):
        # context = super().get_context_data(**kwargs)
        # context.update(self.default_context())
        # return context
        return {
            "bundle": self.bundle,
            "title": f"{self.model._meta.model_name.capitalize()} browse",
        }

    @classmethod
    def browse_data(cls):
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
    def detail(cls, req, create=False, **kwargs):
        # if not create:
        #     query = cls.get_object(kwargs["pk"])
        #     # query = cls.model.objects.filter(pk=kwargs["pk"])
        #     # if not query.count():
        #     #     raise Http404

        # context = cls.default_context()
        # context.update({"bundle": "detail"})
        # # if cls.serializer:
        # if create:
        #     data = cls.serializer(include=cls.detail_include).data
        #     data = cls.add_fields_to_not_created_object(data)
        # else:
        #     data = cls.serializer(
        #         query.first(),
        #         include=cls.detail_include,
        #         exclude=cls.detail_exclude,
        #     ).data

        # labels = {}
        # for field in cls.model._meta.fields:
        #     labels[field.name] = field.verbose_name or field.name

        # context["js_data"].update({
        #     "object": json.dumps(data),
        #     "labels": json.dumps(labels),
        #     "parameters": {k: v for k, v in req.GET.items()},
        # })
        # else:
        #     if create:
        #         context["js_data"].update({
        #             "object": json.dumps(cls.model().as_json())
        #         })
        #     else:
        #         object = cls.list_objects(query, [e for e in cls.enrich])[0]
        #         context["js_data"].update({
        #             "object": json.dumps(object)
        #         })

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

    # @classmethod
    # def save_objects(cls, req):
    #     if req.method != 'POST':
    #         raise Exception()
    #     json_objects = json.loads(req.POST["json_objects"])
    #     # json_objects = json_req.get("json_objects", [])
    #     saved_ids = []
    #     if json_objects:  # and request.user.has_perm('app.add_model/edit')
    #         for json_object in json_objects:
    #             ob = cls.model.from_json(json_object)
    #             ob.save()
    #             saved_ids.append(ob.pk)
    #     query = cls.model.objects.filter(pk__in=saved_ids)
    #     res = cls.list_objects(query, [e for e in cls.enrich])
    #     return JsonResponse({
    #         "saved": True,
    #         "json_objects": res
    #     })

    @classmethod
    def batch_edit_form(cls):
        return cls._edit_form(
            cls.batch_extra_fields, cls.batch_exclude,
            forms.BatchModelMultipleField
        )

    @classmethod
    def edit_form(cls):
        return cls._edit_form(cls.edit_extra_fields, cls.edit_exclude)

    @classmethod
    def _edit_form(
        cls, extra_fields=None, exclude=None, m2m_field=forms.ModelMultipleField
    ):
        fields = [*(extra_fields or [])]
        # widgets = {}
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
                field_classes[m2m.name] = m2m_field

        Meta = type("Meta", (), {
            "model": cls.model,
            "fields": fields,
            "field_classes": field_classes,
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
                        if isinstance(desc.field, models.ManyToManyField):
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
                # query.update(**update)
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
            # ModelForm = type()
            # class ModelForm(django_forms.ModelForm):

            #     class Meta:
            #         model = cls.model
            #         exclude = []

            return type(
                f"Edit{cls.model._meta.model_name.capitalize()}",
                (EditViewBase, ),
                {
                    "model": cls.model,
                    "form": cls.edit_form(),
                    "app_namespace": cls.app_namespace,
                }
            )


class ProfileUpdate(UpdateView):

    template_name = "base.html"
    model = User
    form_class = forms.UserForm
    success_url = reverse_lazy("profile")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        form = ctx["form"]
        ctx["js_data"] = {
            "form": forms.ScreenxSerializer(form, True).serialize()
        }
        ctx["bundle"] = "profile"
        return ctx

    def get_object(self):
        return self.request.user

    def get_form(self):
        form = super().get_form()
        form.fields["username"].disabled = True
        form.fields["username"].help_text = ""
        form.fields["username"].required = False
        form.fields["email"].disabled = True
        return form

    def form_valid(self, form):
        ret = super().form_valid(form)
        msgs(self.request, "Profile was updated")
        return ret


class BigRequest(View):

    def get(self, req):
        name = req.GET.get("name")
        dtype = req.GET.get("type")
        if name and dtype:  # getting user data
            key = req.GET.get("key")
            udir = UserData.user_dir(req.user, dtype)
            ddir = os.path.join(udir, name)
            if key:
                fpath = os.path.join(ddir, f"{key}.json")
                if os.path.exists(fpath):
                    with open(fpath, "r") as r:
                        try:
                            return JsonResponse({
                                "data": json.load(r)
                            })
                        except ValueError:
                            return HttpResponseBadRequest(f"JSON data corrupted: {key}")
                else:
                    return HttpResponseBadRequest(f"Data key doesn't exist: {key}")
            else:
                res = []
                if os.path.isdir(ddir):
                    for i in os.listdir(ddir):
                        fn, fext = os.path.splitext(i)
                        res.append(fn)
                return JsonResponse({
                    "keys": res,
                })

        dpath = tempfile.mkdtemp("bigrequest")
        d = os.path.split(dpath)[1]
        return JsonResponse({
            "dir": d
        })

    def post(self, req):
        key = req.POST.get("key")
        fpath = None
        d = req.POST.get("dir")
        rewrite = bool(int(req.POST.get("rewrite", "0")))
        if key and d:
            fpath = os.path.join(tempfile.gettempdir(), d, f"{key}.json")
        else:
            name = req.POST.get("name")
            dtype = req.POST.get("type")
            init = req.POST.get("init")
            if name and dtype:
                dpath = os.path.join(UserData.user_dir(req.user, dtype), name)
                if init:
                    if os.path.exists(dpath):
                        if rewrite:
                            shutil.rmtree(dpath)
                        else:
                            return HttpResponseBadRequest(f"Name '{name}' already exists")
                    os.mkdir(dpath)
                    return JsonResponse({"status": True})
                fpath = os.path.join(dpath, f"{key}.json")
        if not fpath:
            return HttpResponseBadRequest(
                "Either 'dir' or 'type' and 'name' parameters must be specified to establish "
                "outupt dir. I dunno where to put it."
            )
        data = req.POST["data"]
        with open(fpath, "w") as w:
            w.write(data)
        return JsonResponse({
            "status": True,
        })


def get_attachment(req, aid):
    obj = screenx_models.Attachment.objects.get(pk=aid)
    resp = HttpResponse(obj.file.read())
    fn = os.path.split(obj.file.name)[-1]
    resp["Content-Disposition"] = f'attachment; filename={fn}'
    return resp


class Attachment(View):

    def get_object(self, data):
        try:
            Model = apps.get_model(data["model"])
            return Model.objects.get(pk=data["pk"])
        except Exception as e:
            raise exceptions.BadRequest(f"{type(e).__name__}: {str(e)}")

    def get(self, req):
        obj = self.get_object(req.GET)
        att = screenx_models.Attachment.get_attachments(obj)
        return JsonResponse({
            "results": [
                a.as_json() for a in att
            ]
        })

    def post(self, req):
        try:
            obj = self.get_object(req.POST)
            f = req.FILES["file"]
            screenx_models.Attachment.add_attachment(
                obj, f,
                attachment_type=req.POST.get("type", "")
            )
            return JsonResponse({
                "created": obj.as_json(),
            })
        except Exception as e:
            raise exceptions.BadRequest(f"{type(e).__name__}: {str(e)}")

    def patch(self, req):
        try:
            data = json.loads(req.body)
            # obj = self.get_object(data)
            att = screenx_models.Attachment.objects.get(pk=data["attachment"])
            if "type" in data:
                att.type = data["type"]
            if "filename" in data:
                att.rename(data["filename"])
            att.save()
            return JsonResponse({
                "modified": att.as_json(),
            })
        except Exception as e:
            raise exceptions.BadRequest(f"{type(e).__name__}: {str(e)}")

    def delete(self, req):
        try:
            data = json.loads(req.body)
            att = screenx_models.Attachment.objects.get(
                pk=data["attachment"]
            )
            atts = att.as_json()
            att.delete()
            return JsonResponse({
                "deleted": atts
            })
        except Exception as e:
            raise
            raise exceptions.BadRequest(f"{type(e).__name__}: {str(e)}")

    def dispatch(self, request, *args, **kwargs):
        try:
            return super().dispatch(request, *args, **kwargs)
        except exceptions.BadRequest as e:
            return HttpResponseBadRequest(str(e))


class UserData(View):

    @staticmethod
    def user_dir(user, dtype):
        path = os.path.join(settings.MEDIA_ROOT, "user_data", str(user.pk), dtype)
        if not os.path.exists(path):
            os.makedirs(path)
        return path

    def item(self, name, *, path=None, user=None, type=None):
        """Get item path and is_dir flag"""
        if path is None:
            if user and type:
                path = self.user_dir(user, type)
            else:
                raise exceptions.BadRequest("Path or user and type must be given")
        ipath = os.path.join(path, name)
        ipath_file = f"{ipath}.json"
        if os.path.exists(ipath_file):
            return ipath_file, False
        elif os.path.exists(ipath) and os.path.isdir(ipath):
            return ipath, True

        raise exceptions.BadRequest(f"Item {name} does not exist")

    def param(self, d, param, required):
        val = d.get(param)
        if not val and required:
            raise exceptions.BadRequest(f"No {param} supplied")
        return val

    def name(self, d, required=True):
        return self.param(d, "name", required)

    def type(self, d, required=True):
        return self.param(d, "type", required)

    def get(self, req):
        dtype = self.type(req.GET)
        name = self.name(req.GET, False)
        udir = self.user_dir(req.user, dtype)
        if name:
            path, isdir = self.item(name, path=udir)
            if isdir:
                pass
            else:
                with open(path) as r:
                    return JsonResponse({
                        "data": json.load(r)
                    })
        res = []
        if os.path.exists(udir):
            for i in os.listdir(udir):
                ipath = os.path.join(udir, i)
                if os.path.isfile(ipath):
                    res.append(os.path.splitext(i)[0])
                elif os.path.isdir(ipath):
                    res.append(i)
        res.sort()
        return JsonResponse({"items": res})

    def put(self, req):
        bio = io.BytesIO(req.body)
        data, files = MultiPartParser(req.META, bio, []).parse()

        return self.save_data(req, data, True)

    def post(self, req):
        return self.save_data(req, req.POST)

    def save_data(self, req, data, overwrite=False):
        name = self.name(data)
        dtype = self.type(data)
        data = data.get("data")
        if data is None:
            return HttpResponseBadRequest("No data supplied")
        udir = self.user_dir(req.user, dtype)
        try:
            self.item(name, path=udir)
            if not overwrite:
                return HttpResponseBadRequest(f"Name '{name}' already exist")
        except exceptions.BadRequest:
            pass
        path = os.path.join(udir, f"{name}.json")
        try:
            data = json.loads(data)
            with open(path, "w") as w:
                json.dump(data, w)
            return JsonResponse({
                "status": True,
            })
        except ValueError:
            return HttpResponseBadRequest("Invalid data supplied")

    def delete(self, req):
        name = self.name(req.GET)
        dtype = self.type(req.GET)
        # ignore = req.GET.get("ignoreErrors")
        # try:
        path, is_dir = self.item(name, user=req.user, type=dtype)
        if is_dir:
            shutil.rmtree(path)
        else:
            os.remove(path)
        # except exceptions.BadRequest:
            # if not ignore:
            #     raise
        return JsonResponse({
            "status": True,
        })

    def patch(self, req):
        try:
            data = json.loads(req.body)
            dtype = data["type"]
            udir = self.user_dir(req.user, dtype)
            path, is_dir = self.item(data["oldName"], path=udir)
            new_name = data["newName"]
            try:
                self.item(new_name, user=req.user, type=dtype)
                return HttpResponseBadRequest(f"Name '{new_name}' already exists")
            except exceptions.BadRequest:
                pass
            os.rename(path, os.path.join(udir, f"{new_name}{'' if is_dir else '.json'}"))
            return JsonResponse({
                "status": True,
            })

        except Exception as e:
            raise exceptions.BadRequest(e)

    def dispatch(self, request, *args, **kwargs):
        try:
            return super().dispatch(request, *args, **kwargs)
        except exceptions.BadRequest as e:
            return HttpResponseBadRequest(str(e))


class HomeView(TemplateView):
    template_name = "base.html"

    def get_context_data(self, **kwargs):
        res = super().get_context_data(**kwargs)
        res["bundle"] = "home"

        return res


def get_urls(req):
    urls = json.loads(req.GET["urls"])
    res = []
    for u in urls:
        if isinstance(u, str):
            u = [u]
        name, args, kwargs = u[0], None, None
        if len(u) > 1:
            args = (*(u[1] or []), )
        if len(u) > 2:
            kwargs = u[2]
        try:
            res.append(reverse(name, args=args, kwargs=kwargs))
        except NoReverseMatch:
            res.append(None)
    return JsonResponse({
        "urls": res
    })
