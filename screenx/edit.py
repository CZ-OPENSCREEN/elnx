import abc

from django.views.generic import TemplateView
from django.urls import reverse
from django.http import JsonResponse, Http404
from django.contrib import messages

from screenx.forms import ScreenxSerializer
from screenx.utils import dumps

from api.renderers import ScreenxJSONEncoder


class EditViewBase(abc.ABC, TemplateView):

    template_name = "base.html"
    bundle = "edit_object"
    pk_field = "pk"
    form = None
    form_initial = None
    app_namespace = None

    @abc.abstractmethod
    def model(self):
        return

    def get_context_data(self, **kwargs):
        res = super().get_context_data(**kwargs)
        res["bundle"] = self.bundle
        res["title"] = f"{'Edit' if self.object else 'Add'} {self.model._meta.model_name}"
        self.form_instance = self.form(instance=self.object, initial=self.form_initial)
        form = ScreenxSerializer(self.form_instance).get_result()
        res["js_data"] = {
            "form": dumps(form),
            "pk": dumps(getattr(self.object, self.pk_field) if self.object else None),
            "model_name": dumps(self.model._meta.verbose_name),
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
            "form": ScreenxSerializer(
                self.form(
                    data,
                    instance=self.object,
                    initial=self.form_initial,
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
            f"{self.object.pk}: {self.object.name} {'created' if pk_is_none else 'modified'}"
        )

    def get(self, req, pk=None):
        self.object = None
        if pk:
            try:
                self.object = self.model.objects.get(**{self.pk_field: pk})
            except self.model.DoesNotExist:
                raise Http404(f"{self.model._meta.model_name} '{pk}' does not exist")

        if len(req.accepted_types) == 1 and req.accepts("application/json"):
            return JsonResponse(
                self.serialize_form(),
                encoder=ScreenxJSONEncoder,
            )
        return super().get(req)

    def validate_form(self, form):
        return form.is_valid()

    def form_invalid(self, form):
        return {
            "errors": ["Invalid form"],
            "form": ScreenxSerializer(form).get_result()
        }

    def form_invalid_reponse(self, form):
        return JsonResponse(
            self.form_invalid(form),
            encoder=ScreenxJSONEncoder
        )

    def form_valid(self, form):
        return form.save()

    def post(self, req, pk=None):
        obj = None
        if pk:
            try:
                obj = self.model.objects.get(**{self.pk_field: pk})
            except self.model.DoesNotExist:
                return JsonResponse({
                    "errors": [f"{self.model._meta.model_name} {pk} does not exist"]
                }, encoder=ScreenxJSONEncoder)
        self.object = obj
        form = self.form(req.POST, instance=obj)
        self.form_instance = form
        if not self.validate_form(form):
            return self.form_invalid_reponse(form)
        try:
            self.object = self.form_valid(form)
            self.on_success(pk is None)
            return JsonResponse({
                "url": self.success_url(self.object),
                "object": self.object.as_json(False, False),
            })
        except Exception as e:
            return JsonResponse({
                "errors": [str(e)],
            })
