import json

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth import forms as auth_forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.urls import reverse

from django_utils.forms import FormSerializer

User = get_user_model()


class ScreenxSerializer(FormSerializer):

    def __init__(self, form, disabled2readonly=False):
        super().__init__(form)
        self.d2ro = disabled2readonly

    def get_fields(self):
        res = super().get_fields()
        if self.d2ro:
            for fn, f in res.items():
                if f["disabled"]:
                    f["disabled"] = False
                    f["readonly"] = True
        return res

    def field_ModelAutocomplete(self, field):
        model = field.queryset.model
        return {
            "choices": None,
            "model": model._meta.label,
            "modelAutocomplete": reverse("model-autocomplete"),
            "multiple": getattr(field, "multiple", False),
        }

    def get_result(self):
        res = super().get_result()
        res["extra"] = getattr(self.form, "extra", {})
        return res


class ModelAutocomplete(forms.Widget):

    allow_multiple_selected = False

    def __init__(self, multiple=False, *args, **kwargs):
        self.allow_multiple_selected = multiple
        super().__init__(*args, **kwargs)

    def value_from_datadict(self, data, files, name):
        getter = data.get
        if self.allow_multiple_selected:
            try:
                getter = data.getlist
            except AttributeError:
                pass
        return getter(name)


class ModelField(forms.ModelChoiceField):

    widget = ModelAutocomplete

    def _get_choices(self):
        return []

    def _set_choices(self):
        pass

    choices = property(_get_choices, _set_choices)


class ModelMultipleField(forms.ModelMultipleChoiceField):

    widget = ModelAutocomplete(multiple=True)

    multiple = True

    def _get_choices(self):
        return []

    def _set_choices(self):
        pass

    choices = property(_get_choices, _set_choices)


class BatchModelMultipleField(ModelField):
    """
        Handles m2m relations for batch edit
        Value is JSON encoded Array, e.g.: [{value: 12}, {value: 14, remove: true}]
    """

    multiple = True

    def to_python(self, value):
        res = {
            "add": [],
            "remove": []
        }
        try:
            Model = self.queryset.model
            for val in json.loads(value):
                obj = Model.objects.get(pk=val["value"])
                res["remove" if val.get("remove", False) else "add"].append(obj)

        except Exception:
            raise ValidationError("Invalid value", code="invalid_choice")
        # raise ValidationError("Random error", code="invalid_choice")
        return res


class UserForm(forms.ModelForm):

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "passwd", "passwd_again"]

    passwd = forms.CharField(
        widget=forms.PasswordInput,
        label="Password",
        required=False,
    )

    passwd_again = forms.CharField(
        widget=forms.PasswordInput,
        label="Password again",
        required=False,
    )

    def clean(self):
        super().clean()
        p, pa = self.cleaned_data["passwd"], self.cleaned_data["passwd_again"]
        if p or pa:
            if p != pa:
                self.add_error("passwd_again", "Passwords don't match")
            else:
                try:
                    validate_password(p, self.instance)
                except ValidationError as errors:
                    for error in errors:
                        self.add_error("passwd", error)

    def save(self, *args, **kwargs):
        obj = super().save(*args, **kwargs)
        if self.cleaned_data["passwd"]:
            obj.set_password(self.cleaned_data["passwd"])
            obj.save()
        return obj


class UserChangeForm(auth_forms.UserChangeForm):
    class Meta:
        model = User
        fields = '__all__'
        field_classes = {'username': auth_forms.UsernameField}
