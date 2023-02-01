from django.http import JsonResponse
from django.urls import reverse
from django import forms
from django.conf import settings
from django_registration.backends.activation.views import (
    ActivationView, RegistrationView as BaseRegistrationView
)
from django_registration.exceptions import ActivationError
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model, login

from screenx.views import ScreenxView
from screenx.forms import ScreenxSerializer


User = get_user_model()


class UserForm(UserCreationForm):

    class Meta(UserCreationForm.Meta):
        model = User


class RegistrationView(BaseRegistrationView):

    def get_email_context(self, activation_key):
        ret = super().get_email_context(activation_key)
        ret["activation_url"] = (
            f"{ret['scheme']}://{ret['site']}{reverse('activate', args=[activation_key])}"
        )
        ret["site_name"] = getattr(settings, "SITE_TITLE", "")
        return ret


class ScreenxActivationView(ScreenxView):

    def init_data(self):
        # rv = RegistrationView(request=self.request)
        # print(rv.get_activation_key(User.objects.get(username="test")))

        av = ActivationView(request=self.request)
        try:
            username = av.validate_key(self.activation_key)
            if not username:
                raise ActivationError(
                    ActivationView.ALREADY_ACTIVATED_MESSAGE, code="already_activated"
                )
            return {
                **super().init_data(),
                "form": ScreenxSerializer(UserForm()).get_result(),
                "status": True,
            }
        except Exception as err:
            return {
                **super().init_data(),
                "status": False,
                "message": str(err.args[0])
            }

    def get(self, req, activation_key):
        self.activation_key = activation_key
        return super().get(req)

    def post(self, req, activation_key):
        form = UserForm(req.POST)
        if form.is_valid():
            try:
                av = ActivationView(request=self.request)
                user = av.activate(activation_key=activation_key)
                user.username = form.cleaned_data["username"]
                user.set_password(form.cleaned_data["password1"])
                user.save()
                login(req, user)
                return JsonResponse({
                    "status": True,
                })
            except ActivationError as e:
                return JsonResponse({
                    "status": False,
                    "message": str(e.args[0]),
                })

        else:
            return JsonResponse({
                "status": False,
                "form": ScreenxSerializer(form).get_result(),
            })


class UserInviteForm(forms.ModelForm):

    class Meta(UserForm.Meta):
        model = User
        fields = ("username", "email")

    def clean_email(self):
        mail = self.cleaned_data["email"]
        if not mail:
            self.add_error(
                "email",
                self.fields["email"].error_messages["required"]
            )
        return mail


class ScreenxInviteView(ScreenxView):

    def post(self, req):
        mail = req.POST.get("email")
        form = UserInviteForm({
            "email": mail,
            "username": f"__TEMP_{mail}"[:160],
        })
        try:
            User.objects.get(email=mail)
            return JsonResponse({
                "status": False,
                "message": "User with this E-mail already exists",
            })
        except User.DoesNotExist:
            print
            pass
        if form.is_valid():
            rv = RegistrationView(request=req)
            rv.register(form)
        else:
            return JsonResponse({
                "status": False,
                "errors": form.errors
            })            

        return JsonResponse({
            "status": True,
        })
