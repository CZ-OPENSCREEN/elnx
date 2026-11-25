import json
import logging
from typing import Any
import pyotp

from django import forms
from django.forms.models import model_to_dict
from django.contrib.contenttypes import forms as generic_forms
from django.contrib.auth import forms as auth_forms
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.urls import reverse
from django.conf import settings

from .utils_user_data import validate_orcid
from .models import User, Manufacturer


# class UserGroupForm(forms.ModelForm):
#     class Meta:
#         model = UserGroup
#         fields = ("name", "short_name", "description")

logger = logging.getLogger(__name__)

class FormSerializer:
    def __init__(self, form: forms.BaseFormSet | forms.BaseForm):
        self.form = form
        self.formset = False
        self.pk_field = None
        self.fk_field = None
        if isinstance(self.form, forms.BaseFormSet):
            self.formset = True
        elif not isinstance(self.form, forms.BaseForm):
            raise Exception("Unknown form type")

    def serialize(self):
        return json.dumps(self.get_result())

    def get_result(self):
        initial = self.form.initial
        res: dict[str, Any] = {
            "prefix": self.form.prefix,
        }

        if self.formset:
            assert isinstance(self.form, forms.BaseFormSet)
            id_fields = []
            res["id_fields"] = id_fields
            initial = []
            res["type"] = "FormSet"
            res["canDelete"] = self.form.can_delete
            if isinstance(self.form, forms.BaseModelFormSet):
                self.pk_field = self.form.model._meta.pk.attname
                res["pkField"] = self.pk_field
                id_fields.append(self.pk_field)
            if isinstance(self.form, forms.BaseInlineFormSet):
                self.fk_field = self.form.fk.name
                id_fields.append(self.fk_field)
                res["fkField"] = self.fk_field
                res["fkValue"] = self.form.instance.pk if self.form.instance else ""

            res["data"] = []
            res["errors"] = []
            for idx, form in enumerate(self.form):
                ini = form.initial
                res["data"].append(self.get_data(form, ini, idx))
                res["errors"].append(self.get_errors(form))
        else:
            res["type"] = "Form"
            res["data"] = self.get_data(self.form, initial or {})
            res["errors"] = self.get_errors(self.form)

        meta = getattr(self.form, "_meta", None)
        if meta:
            model = getattr(meta, "model", None)
            if model:
                res["model"] = f"{model._meta.app_label}.{model._meta.model_name}"

        fields = self.get_fields()
        res.update({
            "fields": fields,
            "field_list": list(fields.keys()),
        })

        return res

    def form_fields(self):
        if self.formset:
            assert isinstance(self.form, forms.BaseFormSet)
            for name, field in self.form.form.base_fields.items():
                yield name, field
            if self.pk_field:
                yield self.pk_field, forms.CharField(widget=forms.HiddenInput)
            if self.fk_field:
                val = self.form.instance.pk if self.form.instance else ""
                yield self.fk_field, forms.CharField(
                    widget=forms.HiddenInput, initial=val
                )
        else:
            assert isinstance(self.form, forms.BaseForm)
            for name, field in self.form.fields.items():
                yield name, field

    def get_fields(self):
        res = {}
        for name, field in self.form_fields():
            widget = field.widget
            wname = widget.__class__.__name__

            cfg = {
                "widget": wname,
                "label": str(field.label or name.capitalize()),
                "disabled": field.disabled,
                #  for formsets disable 'required' flag by default
                #  so we can have empty / unsused forms that won't bother us with autovalidation
                "required": not self.formset and field.required,
                "help_text": str(field.help_text),
                "null": field.initial is None,
            }
            if isinstance(field, (forms.MultipleChoiceField, forms.ModelMultipleChoiceField)):
                cfg["multiple"] = True
            # if field.disabled:
            #     cfg["disabled"] = field.disabled
            # if field.required:
            #     cfg["required"] = field.required
            if field.initial is not None:
                cfg["initial"] = self.data_postprocess(name, field, field.initial, None)
            if hasattr(field, "choices"):
                choices = list(field.choices)
                if choices:
                    cfg["choices"] = choices

            ph = widget.attrs.get("placeholder")
            if ph:
                cfg["placeholder"] = ph

            extend = f"field_{wname}"
            if hasattr(self, extend):
                cfg.update(getattr(self, extend)(field))
            if hasattr(field, "serialize_field"):
                cfg.update(field.serialize_field())
            res[name] = cfg
        return res

    def field_NumberInput(self, field):
        res = {
            "min": field.min_value,
            "max": field.max_value,
        }
        if isinstance(field, forms.FloatField):
            res["step"] = "any"
        return res

    def get_data(self, form, initial, index=None):
        res = {}

        for name, field in form.fields.items():
            if form.data:
                val = field.widget.value_from_datadict(
                    form.data, form.files, form.add_prefix(name)
                )
            else:
                val = initial.get(name)
                if val is None and field.initial is not None:
                    if callable(field.initial):
                        val = field.initial()
                    else:
                        val = field.initial
            val = self.data_postprocess(name, field, val, index)
            if hasattr(field, "serialize_value"):
                val = field.serialize_value(val)
            if val is not None:
                res[name] = val

        if getattr(self.form, "can_delete", False):
            if self.pk_field:
                if res.get(self.pk_field):
                    res["DELETE"] = False
            else:
                res["DELETE"] = False

        return res

    @staticmethod
    def data_postprocess(name, field, value, index):
        if callable(value):
            return value()
        else:
            return value

    @staticmethod
    def get_errors(form):
        res = {}
        if hasattr(form, "cleaned_data"):  # i.e. has been validated
            for k, v in form.errors.get_json_data().items():
                res[k] = [x["message"] for x in v]
        return res


class ScreenxSerializer(FormSerializer):

    def __init__(self, form, disabled2readonly=False):
        super().__init__(form)
        self.d2ro = disabled2readonly

    def get_fields(self):
        res = super().get_fields()
        if self.d2ro:
            for f in res.values():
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

    def field_ProteinSelect(self, field):
        return {
            # "url": str(field.url),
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

    def data_postprocess(self, name, field, value, index):
        if name == "tags" and value:
            if isinstance(value, str):
                value = value.split(",")
            return [t if isinstance(t, str) else t.name for t in value]
        return super().data_postprocess(name, field, value, index)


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

        except Exception as e:
            raise ValidationError("Invalid value", code="invalid_choice") from e
        # raise ValidationError("Random error", code="invalid_choice")
        return res


class PlateProductSelect(forms.Widget):
    pass


class TagsInput(forms.Widget):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


class TagsField(forms.Field):
    widget = TagsInput

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


class UserForm(forms.ModelForm):

    class Meta:
        model = User
        fields = [
            "username", "first_name", "last_name", "email",
            "twofa_method", "phone_numbers", "url", "orcid"
        ]

    current_password = forms.CharField(
        widget=forms.PasswordInput,
        label="Current password",
        help_text="Required to change password or two-factor authentication settings",
        required=False,
    )

    passwd = forms.CharField(
        widget=forms.PasswordInput,
        label="New Password",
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

    twofa_auth_confirm = forms.CharField(
        widget=forms.HiddenInput,
        required=False,
    )

    twofa_auth_confirm_key = forms.CharField(
        widget=forms.HiddenInput,
        required=False,
    )

    extraData = forms.JSONField(required=False, initial={})

    def twofa_vals(self, user):
        res: dict[str, str | bool] = {}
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
        self._orig_twofa = self.instance.twofa
        self._orig_twofa_method = self.instance.twofa_method

    def _security_change(self):
        """True if the submitted data changes password or 2FA settings of the user"""
        cd = self.cleaned_data
        if cd.get("passwd") or cd.get("passwd_again"):
            return True
        # self.instance still holds the stored values here (it is updated in _post_clean)
        had_twofa = bool(self._orig_twofa)
        if bool(cd.get("twofa_enabled")) != had_twofa:
            return True
        return had_twofa and cd.get("twofa_method") != self._orig_twofa_method


    def clean(self):
        super().clean()
        is_demo = self.instance.username in settings.DEMO_USERS
        if (
            self._security_change()
            and not self.instance.ldap
            and self.instance.has_usable_password()
            and not self.instance.check_password(self.cleaned_data.get("current_password") or "")
        ):
            self.add_error(
                "current_password",
                "Enter your current password to change password or two-factor authentication",
            )
        p, pa = self.cleaned_data["passwd"], self.cleaned_data["passwd_again"]
        if p or pa:
            if p != pa:
                self.add_error("passwd_again", "Passwords don't match")
            else:
                try:
                    validate_password(p, self.instance)
                    if is_demo:
                        self.add_error("passwd", 'Password cannot be changed for demo users')
                except ValidationError as errors:
                    self.add_error("passwd", errors)

        if (
            self.cleaned_data["twofa_enabled"]
            and self.cleaned_data["twofa_method"] == 'email'
            and not self.instance.email
        ):
            self.add_error("twofa_method", "Cannost set 2FA via E-mail when E-mail is not set.")

        elif self.cleaned_data["twofa_enabled"] and is_demo:
            self.add_error("twofa_method", "2FA cannot be set for demo users.")

        ed = self.cleaned_data["extraData"]
        if "settings" in ed:
            from .views_users import user_settings
            user = self.instance
            if not user.settings:
                user.settings = {}
            if "settings" not in user.settings:
                user.settings["settings"] = {}
            cs = user.settings["settings"]
            try:
                ns = user_settings.set_settings(ed["settings"], cs, user)
                user.settings["settings"] = ns
            except Exception as e:
                logger.info("User settings update failed: %s", e, exc_info=True)
                self.add_error("extraData", str(e))

        orcid = self.cleaned_data["orcid"]
        if orcid:
            try:
                validate_orcid(orcid)
            except ValidationError as errors:
                self.add_error("orcid", errors)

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


class ManufacturerForm(forms.ModelForm):
    class Meta:
        model = Manufacturer
        exclude = ("tags", )

