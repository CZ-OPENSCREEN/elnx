import json
from collections import defaultdict
import pyotp

from django import forms
from django.forms.models import model_to_dict
from django.contrib.contenttypes import forms as generic_forms
from django.contrib.auth import get_user_model
from django.contrib.auth import forms as auth_forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.urls import reverse
# from taggit.forms import TagWidget

from django.conf import settings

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

    def field_PlateProductSelect(self, field):
        res = self.field_ModelAutocomplete(field)
        res["plateproductApi"] = reverse("api:PlateProducts-list")
        res["searchForm"] = reverse("plates:plateproduct-search-form")
        return res

    def get_result(self):
        res = super().get_result()
        res["extra"] = getattr(self.form, "extra", {})
        return res

    # def field_OntologySelect(self, field):
    #     return {
    #         "ontology": field.ontology,
    #         "ontologyLabel": field.ontology_label,
    #         "subset": field.subset,
    #         "maxValues": field.max_values,
    #         "group": field.group,
    #         "service": field.service,
    #         # "defaultValues": field.default_values,
    #         # "searchUrl": reverse("ontology:search", args=(field.ontology,)),
    #         "multiple": True,
    #     }

    def field_ProteinSelect(self, field):
        return {
            "url": str(field.url),
            "multiple": True,
        }

    def field_StructureInput(self, field):
        return {
            "url": str(field.url),
            **{
                k: ScreenxSerializer(v(prefix=field.form_prefix[k])).get_result()
                for k, v in field.forms().items()
            }
            # "existing": field.allow_existing,
        }

    def data_postprocess(cls, name, field, value, index):
        if name == "tags" and value:
            return [t if isinstance(t, str) else t.name for t in value]
        return value


# class OntologyModelForm(forms.ModelForm):
#
#     parameter_model = None
#     parameter_field = None
#     parameter_prefix = "parameter_"
#
#     def __init__(self, data=None, files=None, **kwargs):
#         instance = kwargs.get("instance")
#         if instance:
#             params = defaultdict(list)
#             for p in instance.parameters.all():
#                 sp = {
#                     "value": p.iri,
#                     "label": p.label,
#                 }
#                 if p.iri is None:
#                     sp["custom"] = True
#                 params[p.name].append(sp)
#
#             init = kwargs.get("initial") or {}
#             for n, vals in params.items():
#                 init[f"{self.parameter_prefix}{n.replace(' ', '_')}"] = vals
#
#             # set 'Not applicable' for empty required fields
#             for fn, f in self.base_fields.items():
#                 if isinstance(f, OntologyField) and f.required and not init.get(fn):
#                     init[fn] = False
#
#             kwargs["initial"] = init
#             # print(init)
#         super().__init__(data, files, **kwargs)
#
#     def _save_parameters(self):
#         current_parameters = defaultdict(list)
#         for cp in self.instance.parameters.all():
#             current_parameters[cp.name].append(cp)
#
#         for n, f in self.fields.items():
#             if not isinstance(f, OntologyField):
#                 continue
#             new = self.cleaned_data.get(n, [])
#             if new is False:
#                 for cp in current_parameters[f.name]:
#                     cp.delete()
#                 continue
#             new_iriset = set([p['value'] or p['label'] for p in new])
#             new_map = {p['value'] or p['label']: p for p in new}
#             current = current_parameters[f.name]
#             current_iriset = set([p.iri or p.label for p in current])
#             current_map = {p.iri or p.label: p for p in current}
#
#             for to_del in current_iriset - new_iriset:
#                 current_map[to_del].delete()
#
#             for to_create in new_iriset - current_iriset:
#                 p = new_map[to_create]
#                 self.parameter_model(
#                     name=f.name,
#                     ontology=f.ontology,
#                     iri=p["value"],
#                     label=p["label"],
#                     group=f.group or "",
#                     **{
#                         self.parameter_field: self.instance
#                     }
#                 ).save()
#
#     def _save_parameters_m2m(self):
#         self._orign_save_m2m()
#         self._save_parameters()
#
#     def save(self, commit=True):
#         res = super().save(commit)
#         if commit:
#             self._save_parameters()
#         else:
#             self._orign_save_m2m = self.save_m2m
#             self.save_m2m = self._save_parameters_m2m
#         return res


class ObjectInlineFormSet(forms.BaseInlineFormSet):
    """
    This inline form set is more oriented to models instead of indexes.
    Meaning that initial form are those with existing PK and
    extra forms are without.
    Also won't allow to have empty form among filled forms
    """

    def _get_forms(self, initial=True):
        res = []
        for idx, form in enumerate(self.forms):
            val = self.is_initial(idx)
            if (val and initial) or (not val and not initial):
                res.append(form)
        return res

    def _get_pk_value(self, index):
        pk_field = self.model._meta.pk
        pk_key = f"{self.add_prefix(index)}-{pk_field.name}"
        pk = self.data.get(pk_key)
        if pk:
            to_python = self._get_to_python(pk_field)
            try:
                return to_python(pk)
            except ValidationError:
                pass
        return None

    def is_initial(self, index):
        pk = self._get_pk_value(index)
        return pk is not None
        # return form.cleaned_data.get(self.model._meta.pk.name) is not None

    def _construct_form(self, i, **kwargs):
        form = super()._construct_form(i, **kwargs)
        pk = self._get_pk_value(i)
        if self.is_bound and pk and not form.instance.pk:
            instance = self._existing_object(pk)
            form.instance = instance
            form.initial = model_to_dict(instance, form._meta.fields, form._meta.exclude)
        return form

    @property
    def initial_forms(self):
        return self._get_forms(True)

    @property
    def extra_forms(self):
        return self._get_forms(False)

    @property
    def deleted_forms(self):
        """Return a list of forms that have been marked for deletion."""
        if not self.is_valid() or not self.can_delete:
            return []

        res = []
        for form in self.initial_forms:
            if self._should_delete_form(form):
                res.append(form)
        return res

    def clean(self):
        super().clean()
        empty = False
        for idx, form in enumerate(self.forms):
            if not self.is_initial(idx) and not form.has_changed():  # new empty form
                empty = True
            else:
                if empty:
                    raise ValidationError(
                        "Having empty form among filled forms is not permitted"
                    )


class GenericObjectInlineFormSet(generic_forms.BaseGenericInlineFormSet):
    """
    This inline form set is more oriented to models instead of indexes.
    Meaning that initial form are those with existing PK and
    extra forms are without.
    Also won't allow to have empty form among filled forms
    """

    def _get_forms(self, initial=True):
        res = []
        for idx, form in enumerate(self.forms):
            val = self.is_initial(idx)
            if (val and initial) or (not val and not initial):
                res.append(form)
        return res

    def _get_pk_value(self, index):
        pk_field = self.model._meta.pk
        pk_key = f"{self.add_prefix(index)}-{pk_field.name}"
        pk = self.data.get(pk_key)
        if pk:
            to_python = self._get_to_python(pk_field)
            try:
                return to_python(pk)
            except ValidationError:
                pass
        return None

    def is_initial(self, index):
        pk = self._get_pk_value(index)
        return pk is not None
        # return form.cleaned_data.get(self.model._meta.pk.name) is not None

    def _construct_form(self, i, **kwargs):
        form = super()._construct_form(i, **kwargs)
        pk = self._get_pk_value(i)
        if self.is_bound and pk and not form.instance.pk:
            form.instance = self._existing_object(pk)
        return form

    @property
    def initial_forms(self):
        return self._get_forms(True)

    @property
    def extra_forms(self):
        return self._get_forms(False)

    @property
    def deleted_forms(self):
        """Return a list of forms that have been marked for deletion."""
        if not self.is_valid() or not self.can_delete:
            return []

        res = []
        for form in self.initial_forms:
            if self._should_delete_form(form):
                res.append(form)
        return res

    def clean(self):
        super().clean()
        empty = False
        for idx, form in enumerate(self.forms):
            if not self.is_initial(idx) and not form.has_changed():  # new empty form
                empty = True
            else:
                if empty:
                    raise ValidationError(
                        "Having empty form among filled forms is not permitted"
                    )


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
            if value:
                for val in json.loads(value):
                    obj = Model.objects.get(pk=val["value"])
                    res["remove" if val.get("remove", False) else "add"].append(obj)

        except Exception:
            raise ValidationError("Invalid value", code="invalid_choice")
        # raise ValidationError("Random error", code="invalid_choice")
        return res


# class BatchTagField(forms.CharField):

#     widget = TagWidget

#     def to_python(self, value):
#         if value:
#             return JsonResponse()
#             # res = {"add": [], "remove": []}
#             # try:
#             #     for v in json.loads(value):
#             #         res["remove" if v.get("remove") else "add"].append(v["name"])
#             # except Exception as e:
#             #     print(e)
#             # return res
#         return None


class PlateProductSelect(forms.Widget):
    pass


# class OntologySelect(forms.Widget):
#     pass
#
#
# class OntologyField(forms.Field):
#
#     widget = OntologySelect
#
#     def __init__(
#         self, ontology, name, subset=None, max_values=None,
#         group=None, default_values=None, *args, **kwargs
#     ):
#         super().__init__(*args, **kwargs)
#         self.name = name
#         self.ontology = ontology
#         self.ontology_label = None
#         try:
#             self.ontology_label = settings.ONTOLOGIES[ontology]["label"]
#         except Exception:
#             pass
#         self.subset = subset
#         self.max_values = max_values
#         self.group = group
#         self.default_values = default_values
#
#     def prepare_value(self, value):
#         return json.dumps(value)
#
#     def to_python(self, value):
#         if isinstance(value, str):
#             return json.loads(value)
#         else:
#             return []
#
#     def validate(self, value):
#         if value is False:
#             pass
#         elif self.required and not value:
#             raise ValidationError(self.error_messages['required'], code='required')
#         elif isinstance(value, list):
#             for val in value:
#                 if "label" not in val:
#                     raise ValidationError(f"Missing term label: {val}")
#                 if "value" not in val and not val.get("custom"):
#                     raise ValidationError(f"Missing term value: {val}")
#         else:
#             raise ValidationError("Invalid value for ontology field")
#
#     def has_changed(self, init_value, data_value):
#         return super().has_changed(init_value or [], data_value)


class TagsInput(forms.Widget):
    def __init__(self, *args, **kwargs):
        print(args, kwargs)
        super().__init__(*args, **kwargs)


class TagsField(forms.Field):
    widget = TagsInput

    def __init__(self, *args, **kwargs):
        print(args, kwargs)
        super().__init__(*args, **kwargs)


class UserForm(forms.ModelForm):

    class Meta:
        model = User
        fields = ["username", "first_name", "last_name", "email", "twofa_method"]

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

    twofa_enabled = forms.BooleanField(
        label="Enable two-factor authentication",
        required=False,
    )

    twofa_authenticator = forms.CharField(
        widget=forms.HiddenInput,
        required=False,
    )

    def twofa_vals(self, user):
        res = {}
        if user:
            res["twofa_enabled"] = user.twofa is not None

            if user.twofa and user.twofa_method == 'auth':
                res["twofa_authenticator"] = pyotp.TOTP(
                    user.twofa
                ).provisioning_uri(name=self.instance.username, issuer_name=settings.SITE_TITLE)
        return res

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.initial.update(self.twofa_vals(self.instance))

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

        if (
            self.cleaned_data["twofa_enabled"]
            and self.cleaned_data["twofa_method"] == 'email'
            and not self.instance.email
        ):
            self.add_error("twofa_method", "Cannost set 2FA via E-mail when E-mail is not set.")

    def save(self, commit=True):
        user = super().save(commit=False)

        if not user.ldap and user.has_usable_password():
            if self.cleaned_data["passwd"]:
                user.set_password(self.cleaned_data["passwd"])
        if self.cleaned_data.get("twofa_enabled"):
            if not user.twofa:
                user.twofa = pyotp.random_base32()
        else:
            user.twofa = None
        if commit:
            user.save()
        return user


class UserChangeForm(auth_forms.UserChangeForm):
    class Meta:
        model = User
        fields = '__all__'
        field_classes = {'username': auth_forms.UsernameField}
