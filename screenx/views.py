import json
import datetime
import re

from bitarray import bitarray
from bitarray.util import ba2hex

from django.http import JsonResponse
from django.views.generic import TemplateView, UpdateView
from django.views import View
from django.apps import apps
from django.urls import reverse, path, reverse_lazy
from django.db import models
from django.contrib.auth import authenticate, logout, login
from django.contrib.auth import get_user_model

from . import forms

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


class Browse(TemplateView):

    template_name = "browse.html"
    bundle = "browse"
    model = None
    app_namespace = None
    row_component = "Default"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["bundle"] = self.bundle
        context["browseCfg"] = json.dumps({
            "idlist": reverse(f"{self.app_namespace}:idlist"),
            "getObjects": reverse(f"{self.app_namespace}:get-objects"),
            "rowComponent": self.row_component,
            "getFilters": reverse(f"{self.app_namespace}:get-filters"),
            "filter": reverse(f"{self.app_namespace}:filter", args=("0000", )),
        })

        return context

    @classmethod
    def get_ids(cls):
        return cls.model.objects.all().values_list("pk", flat=True).order_by("pk")

    @classmethod
    def idlist(cls, req):
        return JsonResponse({
            "ids": list(cls.get_ids()),
        })

    @classmethod
    def urls(cls):
        return [
            path("", cls.as_view(), name="browse"),
            path("objects", cls.get_objects, name="get-objects"),
            path("idlist", cls.idlist, name="idlist"),
            path("filter/<str:name>", cls.filter, name="filter"),
            path("filters", cls.list_filters, name="get-filters"),
        ]

    @classmethod
    def get_objects_post(cls, objects):
        pass

    @classmethod
    def get_objects(cls, req):
        res = []
        ids = req.GET.getlist("ids[]")
        for obj in cls.model.objects.filter(pk__in=ids).select_related():
            res.append(obj.as_json())
        cls.get_objects_post(res)
        return JsonResponse({
            "objects": res,
        })

    @classmethod
    def get_filters(cls):
        filters = cls.default_filters()
        filters.update(cls.filters)
        return {k: v for k, v in filters.items() if v is not None}

    @classmethod
    def list_filters(cls, req):
        flist = list(cls.get_filters().values())
        flist.sort(key=lambda f: f["label"])
        return JsonResponse({
            "filters": [
                {
                    k: v for k, v in f.items()
                    if k != "filter"
                } for f in flist
            ]
        })

    @classmethod
    def default_filters(cls):
        res = {}
        strings = (models.CharField, models.TextField)
        numbers = (models.IntegerField, models.FloatField)
        dates = (models.DateTimeField, models.DateField)
        for field in cls.model._meta.fields:
            ftype, fc, extra = None, None, {}
            if isinstance(field, strings):
                ftype = "str"
                fc = cls.filter_attr_string
            elif isinstance(field, numbers):
                ftype = "num"
                fc = cls.filter_attr_num
            elif isinstance(field, models.ForeignKey):
                ftype = "select"
                model = field.related_model
                extra["model"] = f"{model._meta.app_label}.{model._meta.model_name}"
                fc = cls.filter_fk
            elif isinstance(field, dates):
                ftype = "date"
                fc = cls.filter_attr_date

            fr = {
                "name": field.name,
                "label": field.verbose_name,
                "type": ftype,
                "filter": cls.filter_factory(fc, field.name)
            }
            if field.choices:
                fr["choices"] = field.choices
            fr.update(extra)
            res[field.name] = fr

        return res

    @staticmethod
    def filter_factory(fc, attr):
        def ret(**kwargs):
            return fc(attr, **kwargs)
        return ret

    @classmethod
    def filter_attr_string(cls, attr, value, mode="contains", **kwargs):
        return cls.model.objects.filter(**{
            f"{attr}__i{mode}": value
        }).values_list("pk", flat=True)

    @classmethod
    def filter_attr_num(cls, attr, value, value2=None, mode="exact", **kwargs):
        if mode == "range":
            f = {
                f"{attr}__gte": value,
                f"{attr}__lte": value2,
            }
        else:
            f = {
                f"{attr}__{mode}": value
            }
        return cls.model.objects.filter(**f).values_list("pk", flat=True)

    @classmethod
    def filter_fk(cls, attr, value, **kwargs):
        return cls.model.objects.filter(**{attr: value}).values_list("pk", flat=True)

    @classmethod
    def filter_attr_date(cls, attr, date, date2=None, mode="exact", **kwargs):
        fmt = "%Y/%m/%d"
        date = datetime.datetime.strptime(date, fmt)
        date2 = datetime.datetime.strptime(date2, fmt) if date2 else None
        if mode == "exact":
            mode = "range"
            date2 = date
        if mode == "range":
            date = datetime.datetime.combine(date, datetime.time.min)
            date2 = datetime.datetime.combine(date2, datetime.time.max)

        return cls.filter_attr_num(attr, date, date2, mode, **kwargs)

    @classmethod
    def filter(cls, req, name):
        params = json.loads(req.GET.get("params", "{}"))
        print(params)
        ids = set(cls.get_filters()[name]["filter"](**params))
        arr = [id in ids for id in cls.get_ids()]
        arr.extend([False for x in range(4 - (len(arr) % 4))])
        arr.reverse()
        ba = bitarray(arr)

        return JsonResponse({
            "bfp": f"0x{ba2hex(ba)}"
        })


def model_autocomplete(req):
    m = req.GET["model"]
    app, model_name = m.split(".")
    app = apps.get_app_config(app)
    model = app.get_model(model_name)
    query = req.GET["q"]
    get_all = False
    if query == "__GET__":
        if model.objects.all().count() <= 50:
            get_all = True
        else:
            return JsonResponse({
                "results": False,
            })
    q = models.Q()
    if not get_all:
        fields = []
        for field in model._meta.fields:
            if isinstance(field, models.CharField):
                fields.append(field.attname)

        for qp in re.split(r"\s+", query):
            oq = models.Q()
            for field in fields:
                oq |= models.Q(**{f"{field}__icontains": qp})
            intval = None
            try:
                intval = int(qp)
            except ValueError:
                pass
            oq |= models.Q(pk=intval)
            q &= oq
    res = []
    for obj in model.objects.filter(q).select_related():
        res.append(obj.as_json())
    return JsonResponse({
        "results": res,
    })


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

# @method_decorator(login_required, name='dispatch')
# class UpdateView(FormView):
#     template_name = 'user_profile.html'
#     form_class = UpdateProfileForm
#     success_url = reverse_lazy('users:profile')

#     def get_context_data(self, **kwargs):
#         kwargs['instance'] = User.objects.prefetch_related('organization').get(
#             username=self.request.user)
#         user = User.objects.get(username=self.request.user)
#         context = super(UpdateView, self).get_context_data(**kwargs)
#         context['username'] = self.request.user
#         if context['username']:
#             context['instance'] = context['form'].instance
#         # submissions = core_models.Submission.objects.filter(user=self.request.user)
#         context["submissions"] = user.collaboration_set.select_related(
#             "submission").all().order_by("-submission__created")
#         context["active_tab"] = self.request.GET.get("tab")
#         return context

#     def get_form_kwargs(self):
#         kwargs = super(UpdateView, self).get_form_kwargs()
#         kwargs['instance'] = User.objects.prefetch_related('organization').get(
#             username=self.request.user)
#         return kwargs

#     def form_valid(self, form):
#         form.save()
#         return super(UpdateView, self).form_valid(form)

#     def get_form(self):
#         form = super(UpdateView, self).get_form()
#         form.fields["username"].disabled = True
#         form.fields["username"].help_text = ""
#         form.fields["username"].required = False
#         form.fields["email"].disabled = True
#         return form