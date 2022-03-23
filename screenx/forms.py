import json
from collections import defaultdict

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

    def field_OntologySelect(self, field):
        return {
            "ontology": field.ontology,
            "subset": field.subset,
            "maxValues": field.max_values,
            "group": field.group,
            "searchUrl": reverse("ontology:search", args=(field.ontology,)),
            "multiple": True,
        }


class OntologyModelForm(forms.ModelForm):

    parameter_model = None
    parameter_field = None
    parameter_prefix = "parameter_"

    def __init__(self, data=None, files=None, /, **kwargs):
        instance = kwargs.get("instance")
        if instance:
            params = defaultdict(list)
            for p in instance.parameters.all():
                sp = {
                    "value": p.iri,
                    "label": p.label,
                }
                if p.iri is None:
                    sp["custom"] = True
                params[p.name].append(sp)

            init = kwargs.get("initial") or {}
            for n, vals in params.items():
                init[f"{self.parameter_prefix}{n.replace(' ', '_')}"] = vals
            kwargs["initial"] = init
            # print(init)
        super().__init__(data, files, **kwargs)

    def _save_parameters(self):
        current_parameters = defaultdict(list)
        for cp in self.instance.parameters.all():
            current_parameters[cp.name].append(cp)

        for n, f in self.fields.items():
            if not isinstance(f, OntologyField):
                continue
            new = self.cleaned_data.get(n, [])
            if new is False:
                for cp in current_parameters[f.name]:
                    cp.delete()
                continue
            new_iriset = set([p['value'] or p['label'] for p in new])
            new_map = {p['value'] or p['label']: p for p in new}
            current = current_parameters[f.name]
            current_iriset = set([p.iri or p.label for p in current])
            current_map = {p.iri: p or p.label for p in current}

            for to_del in current_iriset - new_iriset:
                current_map[to_del].delete()

            for to_create in new_iriset - current_iriset:
                p = new_map[to_create]
                self.parameter_model(
                    name=f.name,
                    ontology=f.ontology,
                    iri=p["value"],
                    label=p["label"],
                    group=f.group or "",
                    **{
                        self.parameter_field: self.instance
                    }
                ).save()

    def _save_parameters_m2m(self):
        self._orign_save_m2m()
        self._save_parameters()

    def save(self, commit=True):
        super().save(commit)
        if commit:
            self._save_parameters()
        else:
            self._orign_save_m2m = self.save_m2m
            self.save_m2m = self._save_parameters_m2m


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


class OntologySelect(forms.Widget):
    pass


class OntologyField(forms.Field):

    widget = OntologySelect

    def __init__(self, ontology, name, subset=None, max_values=None, group=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.name = name
        self.ontology = ontology
        self.subset = subset
        self.max_values = max_values
        self.group = group

    def prepare_value(self, value):
        return json.dumps(value)

    def to_python(self, value):
        return json.loads(value)

    def validate(self, value):
        if value is False:
            pass
        elif isinstance(value, list):
            for val in value:
                if "label" not in val:
                    raise ValidationError(f"Missing term label: {val}")
                if "value" not in val:
                    raise ValidationError(f"Missing term value: {val}")
        else:
            raise ValidationError("Invalid value for ontology field")

    def has_changed(self, initial, data):
        pass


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
