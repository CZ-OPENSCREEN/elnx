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
        }


class ModelAutocomplete(forms.Widget):
    pass

class ModelField(forms.Field):

    widget = ModelAutocomplete

    default_error_messages = {
        'invalid_object': 'Enter a valid object',
    }

    def __init__(
        self, queryset, *,
        required=True, widget=None, label=None, initial=None,
        help_text='', to_field_name=None, blank=False,
        # these are not actually needed, its just to filter them out for super init
        empty_label="---------", limit_choices_to=None,
        **kwargs
    ):
        super().__init__(
            required=required, widget=widget, label=label,
            initial=initial, help_text=help_text, **kwargs
        )
        self.queryset = queryset
        self.to_field_name = to_field_name

    def prepare_value(self, value):
        if hasattr(value, '_meta'):
            if self.to_field_name:
                return value.serializable_value(self.to_field_name)
            else:
                return value.pk
        return super().prepare_value(value)

    def to_python(self, value):
        if value in self.empty_values:
            return None
        try:
            key = self.to_field_name or 'pk'
            if isinstance(value, self.queryset.model):
                value = getattr(value, key)
            value = self.queryset.get(**{key: value})
        except (ValueError, TypeError, self.queryset.model.DoesNotExist):
            raise ValidationError(self.error_messages['invalid_object'], code='invalid_object')
        return value

    def has_changed(self, initial, data):
        if self.disabled:
            return False
        initial_value = initial if initial is not None else ''
        data_value = data if data is not None else ''
        return str(self.prepare_value(initial_value)) != str(data_value)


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
