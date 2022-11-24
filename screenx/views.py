import json
import os
import tempfile
import shutil
import magic
import pyotp
import datetime

from django.http import (
    JsonResponse, HttpResponse, HttpResponseBadRequest
)
from django.views.generic import TemplateView, View  # , UpdateView
from django.urls import reverse, reverse_lazy  # , path
from django.contrib.auth import authenticate, logout, login
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core import exceptions
from django.urls.exceptions import NoReverseMatch
from django.apps import apps
from django.conf import settings
from django.db.models import Count
from django.core.mail import send_mail
from django.utils import timezone
from taggit import models as tg_models

from . import forms, models as screenx_models
from .base import ScreenxView
from screenx import utils


User = get_user_model()


class Login(View):

    def post(self, req):
        username = req.POST["username"]
        password = req.POST["password"]
        user = authenticate(req, username=username, password=password)
        if user and user.twofa:
            otp = req.POST.get("otp")
            twofa_method = User.TwofaMethods(user.twofa_method)
            if otp:
                otp = otp.replace(" ", "")
                if twofa_method is User.TwofaMethods.auth:
                    n = pyotp.TOTP(user.twofa).now()
                    if otp != n:
                        return JsonResponse({
                            "status": False,
                            "twofa_failed": True
                        })
                else:
                    lv = screenx_models.LoginVerification.objects.filter(
                        user=user
                    ).order_by("-created")[0]
                    if lv.created + datetime.timedelta(minutes=2) < timezone.now():
                        return JsonResponse({
                            "status": False,
                            "twofa_expired": True,
                        })
                    if pyotp.HOTP(user.twofa).at(lv.count) != otp:
                        return JsonResponse({
                            "status": False,
                            "twofa_failed": True
                        })
            else:
                resp = {
                    "status": True,
                    "twofa_method": twofa_method.name,
                }
                if twofa_method is User.TwofaMethods.email:
                    lv = screenx_models.LoginVerification(user=user)
                    lv.save()
                    resp["twofa_expires"] = lv.created + datetime.timedelta(minutes=2)
                    send_mail(
                        "ScreenX login",
                        f"""Your one time password for log into ScreenX is: {
                            pyotp.HOTP(user.twofa).at(lv.count)
                        }""",
                        "login@screenx.cz", [user.email]
                    )
                return JsonResponse(resp)
        if user:
            login(req, user)
        return JsonResponse({
            "status": user is not None,
        })

    def get(self, req):
        logout(req)
        return JsonResponse({
            "status": True,
        })


class ProfileUpdate(ScreenxView):

    app = "profile"
    title = "User profile"
    form_class = forms.UserForm
    success_url = reverse_lazy("profile")

    def init_data(self):
        user = self.request.user
        form = forms.UserForm(instance=user)
        form.fields["username"].disabled = True
        form.fields["username"].help_text = ""
        form.fields["username"].required = False
        form.fields["email"].disabled = True
        return {
            **super().init_data(),
            "form": forms.ScreenxSerializer(form, True).get_result()
        }

    def post(self, req):
        form = forms.UserForm(req.POST, instance=self.request.user)
        if form.is_valid():
            usr = form.save()
            sform = forms.ScreenxSerializer(form).get_result()
            sform["data"].update(form.twofa_vals(usr))
            return JsonResponse({
                "status": True,
                "form": sform
            })
        else:
            return JsonResponse({
                "form": forms.ScreenxSerializer(form).get_result()
            })


class BigRequest(View):

    def get(self, req):
        name = req.GET.get("name")
        dtype = req.GET.get("type")
        if name and dtype:  # getting user data
            key = req.GET.get("key")
            udir = UserData.user_dir(req.user, dtype)
            ddir = os.path.join(udir, name)
            if key:
                fpath = os.path.join(ddir, f"{key}.json")
                if os.path.exists(fpath):
                    with open(fpath, "r") as r:
                        try:
                            return JsonResponse({
                                "data": json.load(r)
                            })
                        except ValueError:
                            return HttpResponseBadRequest(f"JSON data corrupted: {key}")
                else:
                    return HttpResponseBadRequest(f"Data key doesn't exist: {key}")
            else:
                res = []
                if os.path.isdir(ddir):
                    for i in os.listdir(ddir):
                        fn, fext = os.path.splitext(i)
                        res.append(fn)
                return JsonResponse({
                    "keys": res,
                })

        dpath = tempfile.mkdtemp("bigrequest")
        d = os.path.split(dpath)[1]
        return JsonResponse({
            "dir": d
        })

    def post(self, req):
        key = req.POST.get("key")
        fpath = None
        d = req.POST.get("dir")
        rewrite = bool(int(req.POST.get("rewrite", "0")))
        if key and d:
            fpath = os.path.join(tempfile.gettempdir(), d, f"{key}.json")
        else:
            name = req.POST.get("name")
            dtype = req.POST.get("type")
            init = req.POST.get("init")
            if name and dtype:
                dpath = os.path.join(UserData.user_dir(req.user, dtype), name)
                if init:
                    if os.path.exists(dpath):
                        if rewrite:
                            shutil.rmtree(dpath)
                        else:
                            return HttpResponseBadRequest(f"Name '{name}' already exists")
                    os.mkdir(dpath)
                    return JsonResponse({"status": True})
                fpath = os.path.join(dpath, f"{key}.json")
        if not fpath:
            return HttpResponseBadRequest(
                "Either 'dir' or 'type' and 'name' parameters must be specified to establish "
                "outupt dir. I dunno where to put it."
            )
        data = req.POST["data"]
        with open(fpath, "w") as w:
            w.write(data)
        return JsonResponse({
            "status": True,
        })


def get_attachment(req, aid):
    obj = screenx_models.Attachment.objects.get(pk=aid)
    mime_type = req.GET.get("response_type")
    if not mime_type:
        mime_type = magic.from_buffer(obj.file.read(2048), mime=True)
    cd = "attachment"
    if mime_type.split("/")[0] in {'application', 'image'}:
        cd = "inline"
    obj.file.seek(0)
    resp = HttpResponse(obj.file.read(), content_type=mime_type)
    fn = os.path.split(obj.file.name)[-1]
    # if not req.GET.get("content"):
    resp["Content-Disposition"] = f'{cd}; filename={fn}'
    return resp


class Attachment(View):

    def get_object(self, data):
        try:
            Model = apps.get_model(data["model"])
            return Model.objects.get(pk=data["pk"])
        except Exception as e:
            raise exceptions.BadRequest(f"{type(e).__name__}: {str(e)}")

    def get(self, req):
        obj = self.get_object(req.GET)
        att = screenx_models.Attachment.get_attachments(obj)
        return JsonResponse({
            "results": [
                a.as_json() for a in att
            ]
        })

    def post(self, req):
        try:
            obj = self.get_object(req.POST)
            for f in req.FILES.getlist("file"):
                screenx_models.Attachment.add_attachment(
                    obj, f,
                    attachment_type=req.POST.get("type", "")
                )
            return JsonResponse({
                "created": obj.as_json(),
            })
        except Exception as e:
            raise exceptions.BadRequest(f"{type(e).__name__}: {str(e)}")

    def patch(self, req):
        try:
            data = json.loads(req.body)
            # obj = self.get_object(data)
            att = screenx_models.Attachment.objects.get(pk=data["attachment"])
            if "type" in data:
                att.type = data["type"]
            if "filename" in data:
                att.rename(data["filename"])
            att.save()
            return JsonResponse({
                "modified": att.as_json(),
            })
        except Exception as e:
            raise exceptions.BadRequest(f"{type(e).__name__}: {str(e)}")

    def delete(self, req):
        try:
            data = json.loads(req.body)
            att = screenx_models.Attachment.objects.get(
                pk=data["attachment"]
            )
            atts = att.as_json()
            att.delete()
            return JsonResponse({
                "deleted": atts
            })
        except Exception as e:
            raise
            raise exceptions.BadRequest(f"{type(e).__name__}: {str(e)}")

    def dispatch(self, request, *args, **kwargs):
        try:
            return super().dispatch(request, *args, **kwargs)
        except exceptions.BadRequest as e:
            return HttpResponseBadRequest(str(e))


class UserData(View):

    @staticmethod
    def user_dir(user, dtype):
        path = os.path.join(settings.MEDIA_ROOT, "user_data", str(user.pk), dtype)
        if not os.path.exists(path):
            os.makedirs(path)
        return path

    def item(self, name, *, path=None, user=None, type=None):
        """Get item path and is_dir flag"""
        if path is None:
            if user and type:
                path = self.user_dir(user, type)
            else:
                raise exceptions.BadRequest("Path or user and type must be given")
        ipath = os.path.join(path, name)
        ipath_file = f"{ipath}.json"
        if os.path.exists(ipath_file):
            return ipath_file, False
        elif os.path.exists(ipath) and os.path.isdir(ipath):
            return ipath, True

        raise exceptions.BadRequest(f"Item {name} does not exist")

    def param(self, d, param, required):
        val = d.get(param)
        if not val and required:
            raise exceptions.BadRequest(f"No {param} supplied")
        return val

    def name(self, d, required=True):
        return self.param(d, "name", required)

    def type(self, d, required=True):
        return self.param(d, "type", required)

    def get(self, req):
        dtype = self.type(req.GET)
        name = self.name(req.GET, False)
        udir = self.user_dir(req.user, dtype)
        if name:
            path, isdir = self.item(name, path=udir)
            if isdir:
                pass
            else:
                with open(path) as r:
                    return JsonResponse({
                        "data": json.load(r)
                    })
        res = []
        if os.path.exists(udir):
            for i in os.listdir(udir):
                ipath = os.path.join(udir, i)
                if os.path.isfile(ipath):
                    res.append(os.path.splitext(i)[0])
                elif os.path.isdir(ipath):
                    res.append(i)
        res.sort()
        return JsonResponse({"items": res})

    def put(self, req):
        data = utils.parse_request_data(req)

        return self.save_data(req, data, True)

    def post(self, req):
        return self.save_data(req, req.POST)

    def save_data(self, req, data, overwrite=False):
        name = self.name(data)
        dtype = self.type(data)
        data = data.get("data")
        if data is None:
            return HttpResponseBadRequest("No data supplied")
        udir = self.user_dir(req.user, dtype)
        try:
            self.item(name, path=udir)
            if not overwrite:
                return HttpResponseBadRequest(f"Name '{name}' already exist")
        except exceptions.BadRequest:
            pass
        path = os.path.join(udir, f"{name}.json")
        try:
            data = json.loads(data)
            with open(path, "w") as w:
                json.dump(data, w)
            return JsonResponse({
                "status": True,
            })
        except ValueError:
            return HttpResponseBadRequest("Invalid data supplied")

    def delete(self, req):
        name = self.name(req.GET)
        dtype = self.type(req.GET)
        # ignore = req.GET.get("ignoreErrors")
        # try:
        path, is_dir = self.item(name, user=req.user, type=dtype)
        if is_dir:
            shutil.rmtree(path)
        else:
            os.remove(path)
        # except exceptions.BadRequest:
            # if not ignore:
            #     raise
        return JsonResponse({
            "status": True,
        })

    def patch(self, req):
        try:
            data = json.loads(req.body)
            dtype = data["type"]
            udir = self.user_dir(req.user, dtype)
            path, is_dir = self.item(data["oldName"], path=udir)
            new_name = data["newName"]
            try:
                self.item(new_name, user=req.user, type=dtype)
                return HttpResponseBadRequest(f"Name '{new_name}' already exists")
            except exceptions.BadRequest:
                pass
            os.rename(path, os.path.join(udir, f"{new_name}{'' if is_dir else '.json'}"))
            return JsonResponse({
                "status": True,
            })

        except Exception as e:
            raise exceptions.BadRequest(e)

    def dispatch(self, request, *args, **kwargs):
        try:
            return super().dispatch(request, *args, **kwargs)
        except exceptions.BadRequest as e:
            return HttpResponseBadRequest(str(e))


class TagsView(View):

    def get_model(self, data):
        return apps.get_model(data["model"])

    def init(self, data=None):
        if data is None:
            data = json.loads(self.request.body)
            self.data = data
        pk = data["pk"]
        Model = self.get_model(data)
        self.object = Model.objects.get(pk=pk)

    def autocomplete(self, data):
        # data = self.request.GET
        term = data.get("term", "")
        model = self.get_model(data)
        ct = ContentType.objects.get_for_model(model)
        # tg_models.TaggedItem.objects.filter(content_type=ct, )
        ids = data.get("ids")
        if ids:
            ids = json.loads(ids)
        params = {
            "taggit_taggeditem_items__content_type": ct,
            "name__icontains": term,
        }
        if ids:
            params["taggit_taggeditem_items__object_id__in"] = ids
        res = tg_models.Tag.objects.filter(
            **params
        ).annotate(count=Count("taggit_taggeditem_items")).values_list("name", "count")
        tags = []
        for name, count in res:
            tags.append({
                "name": name,
                "count": count,
            })
        return JsonResponse({
            "tags": tags,
        })

    def get(self, req):
        if req.GET.get("action") == "autocomplete":
            return self.autocomplete(req.GET)
        self.init(req.GET)
        tags = self.object.tags.names()
        return JsonResponse({
            "tags": list(tags),
        })

    def post(self, req):
        return self.autocomplete(req.POST)

    def patch(self, req):
        self.init()
        tags = []
        if "tags" in self.data:
            tags = self.data["tags"]
        else:
            tags.append(self.data["tag"])
        self.object.tags.add(*tags)
        return JsonResponse({
            "status": True,
        })

    def put(self, req):
        self.init()
        self.object.tags.set(self.data["tags"])
        return JsonResponse({
            "status": True,
        })

    def delete(self, req):
        self.init()
        tag = self.data["tag"]
        if tag is True:
            self.object.tags.clear()
        self.object.tags.remove(tag)
        return JsonResponse({
            "status": True,
        })


class HomeView(ScreenxView):
    app = "home"


def get_urls(req):
    urls = json.loads(req.GET["urls"])
    res = []
    for u in urls:
        if isinstance(u, str):
            u = [u]
        name, args, kwargs = u[0], None, None
        if len(u) > 1:
            args = (*(u[1] or []), )
        if len(u) > 2:
            kwargs = u[2]
        try:
            res.append(reverse(name, args=args, kwargs=kwargs))
        except NoReverseMatch:
            res.append(None)
    return JsonResponse({
        "urls": res
    })


class SettingsView(View):

    def post(self, req):
        try:
            key = req.POST["key"]
            val = json.loads(req.POST["settings"])
            settings, created = screenx_models.UserSetting.objects.get_or_create(
                user=req.user, key=key, defaults={"settings": val}
            )
            if not created:
                settings.settings = val
                settings.save()
            return JsonResponse({
                "status": True,
            })
        except Exception as e:
            return JsonResponse({
                "status": False,
                "messages": str(e),
            })

    def get(self, req):
        try:
            return JsonResponse(
                screenx_models.UserSetting.model.get(
                    user=req.user, key=req.GET["key"]
                ).values_list("settings", flat=True)
            )
        except screenx_models.UserSetting.DoesNotExist:
            return JsonResponse({})
