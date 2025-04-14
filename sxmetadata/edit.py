from django import forms

from screenx.base import EditViewBase

import json

from django.views import View
from django.http import JsonResponse, Http404
from django.db.models import Q
from django.db import transaction
from django.core.exceptions import PermissionDenied

from sxmetadata.api import serializers
from screenx.base import Browse
from screenx.models import UserGroup
from .models import MetadataTemplate



class TemplateForm(forms.ModelForm):
    class Meta:
        model = MetadataTemplate
        exclude = ["created", "modified"]


class TemplateEdit(EditViewBase):
    model = MetadataTemplate
    app_namespace = "templates"
    template_component = True

    form = TemplateForm

    def check_permission(self, pk):
        perm = self.perm_name("change" if pk else "add")
        if not self.request.user.has_perm(perm):
            raise PermissionDenied()

    def validate_form(self, form):
        ret = form.is_valid()
        if form.instance.user == self.request.user:
            return ret
        else:
            # form.errors.get("user", [])
            # return False
            raise PermissionDenied()

    def form_valid(self, form):
        self.saved = True
        return form.save()
