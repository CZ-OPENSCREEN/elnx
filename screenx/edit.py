import abc

from django.views.generic import TemplateView
from django.urls import reverse
from django.http import JsonResponse, Http404

from screenx.forms import ScreenxSerializer
from screenx.utils import dumps

from api.renderers import ScreenxJSONEncoder


class EditViewBase(abc.ABC, TemplateView):

    template_name = "base.html"
    bundle = "edit_object"
    pk_field = "pk"
    form = None
    app_namespace = None

    @abc.abstractmethod
    def model(self):
        return

    def get_context_data(self, **kwargs):
        res = super().get_context_data(**kwargs)
        res["bundle"] = self.bundle
        form = ScreenxSerializer(
            self.form(instance=self.object),
        ).get_result()
        res["js_data"] = {
            "form": dumps(form),
            "pk": dumps(getattr(self.object, self.pk_field) if self.object else None),
        }
        res["urls"] = {
            "add": reverse(f"{self.app_namespace}:add"),
            "detail": reverse(
                f"{self.app_namespace}:detail", args=("0000", )
            ),
            "edit": reverse(
                f"{self.app_namespace}:edit", args=("0000", )
            ),
            "browse": reverse(f"{self.app_namespace}:browse"),
        }
        return res

    def serialize_form(self, data=None):
        return {
            "form": ScreenxSerializer(self.form(data, instance=self.object)).get_result()
        }

    def success_url(self, obj):
        return reverse(f"{self.app_namespace}:edit", args=(getattr(obj, self.pk_field), ))

    def on_success(self, pk_is_none):
        pass

    def get(self, req, pk=None):
        self.object = None
        if pk:
            try:
                self.object = self.model.objects.get(**{self.pk_field: pk})
            except self.model.DoesNotExist:
                raise Http404(f"{self.model._meta.model_name} '{pk}' does not exist")

        if req.content_type == "application/json":
            return JsonResponse(
                self.serialize_form(),
                encoder=ScreenxJSONEncoder,
            )
        return super().get(req)

    def post(self, req, pk=None):
        obj = None
        if pk:
            try:
                obj = self.model.objects.get(**{self.pk_field: pk})
            except self.model.DoesNotExist:
                return JsonResponse({
                    "errors": [f"{self.model._meta.model_name} {pk} does not exist"]
                }, encoder=ScreenxJSONEncoder)
        form = self.form(req.POST, instance=obj)
        if not form.is_valid():
            return JsonResponse({
                "errors": ["Invalid form"],
                "form": ScreenxSerializer(form).get_result()
            }, encoder=ScreenxJSONEncoder)
        try:
            obj = form.save()
        except Exception as e:
            return JsonResponse({
                "errors": [str(e)],
            })
        self.on_success(pk is None)
        return JsonResponse({
            "url": self.success_url(obj)
        })
