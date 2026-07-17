# from collections import defaultdict
import logging
import json
import os
import tempfile
import shutil

from typing import TypedDict
import magic

from django.http import (
    HttpRequest, JsonResponse, HttpResponseBadRequest, HttpResponseNotFound,
)
from django.views.decorators.http import require_http_methods
from django.views.generic import View  # , UpdateView
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core import exceptions
from django.urls.exceptions import NoReverseMatch
from django.apps import apps
from django.db.models import Count
from taggit import models as tg_models
from celery.result import AsyncResult

from . import models as screenx_models
from . import utils_user_data as user_data
from .base import ScreenxView
from . import utils
from . import views_users


logger = logging.getLogger(__name__)
User = get_user_model()


class BigRequest(View):  # TODO: test

    def get(self, req: HttpRequest):
        name = req.GET.get("name")
        rewrite = bool(int(req.GET.get("rewrite", "0")))
        init = bool(int(req.GET.get("init", "0")))
        dtype = req.GET.get("type")
        if init:
            dir = user_data.init_tmpdir(req.user, dtype, name, rewrite)
            return JsonResponse({
                "dir": dir
            })
        elif name and dtype:  # getting user data
            ddir = user_data.targetpath(req.user, dtype, name)
            encoded_keys = True
            if not os.path.exists(ddir):
                # Previous versions did not use any encoding scheme.
                # For compatibility, try raw `name` as the directory name
                # Similarly, keys were not encoded, so we disable encoding if we detect old folder
                user_dir = os.path.dirname(ddir)
                if os.path.exists(user_dir) and name in os.listdir(user_dir):

                    ddir = utils.join_path(user_dir, name)
                    encoded_keys = False

            keys = user_data.list_keys(ddir, encoded_keys)

            key = req.GET.get("key")
            if key:
                if key in keys and os.path.exists(keys[key]):
                    with open(keys[key], "r") as r:
                        try:
                            return JsonResponse({
                                "data": json.load(r)
                            })
                        except ValueError:
                            logger.info("BugRequest JSON corrupted: %s: %s", key, exc_info=True)
                            return HttpResponseBadRequest(f"JSON data corrupted: {key}")
                else:
                    return HttpResponseBadRequest(f"Data key doesn't exist: {key}")
            else:
                return JsonResponse({
                    "keys": [*keys.keys()],
                })
        return HttpResponseBadRequest()

    def post(self, req: HttpRequest):
        post = json.loads(req.body)
        tmpdir = user_data.tmpdir(req.user, str(post["dir"]))
        finish = bool(int(post.get("finish", "0")))
        if finish:  # all data transferred -> move it to user folder
            name = str(post["name"])  # TODO: fix - dont move when finish??
            dtype = str(post["type"])
            rewrite = bool(int(post.get("rewrite", "0")))
            dpath = user_data.targetpath(req.user, dtype, name)
            if os.path.exists(dpath):
                if rewrite:
                    shutil.rmtree(dpath)
                else:
                    return HttpResponseBadRequest()
            shutil.move(tmpdir, dpath)  # TODO: transactional move?
            return JsonResponse({"status": True})
        key = str(post["key"])
        fpath = user_data.key_path(tmpdir, key)
        data = post["data"]
        user_data.write_json_file(fpath, data)
        return JsonResponse({
            "status": True,
        })

    def delete(self, req: HttpRequest):
        data = json.loads(req.body)
        dpath = user_data.tmpdir(req.user, str(data["dir"]))
        if os.path.exists(dpath):
            shutil.rmtree(dpath)
            return JsonResponse({"status": True})
        return JsonResponse({"status": False})


def get_attachment(req: HttpRequest, aid):
    obj = screenx_models.Attachment.objects.get(pk=aid)
    mime_type = req.GET.get("response_type")
    try:
        if not mime_type:
            mime_type = magic.from_buffer(obj.file.read(2048), mime=True)
        download = mime_type.split("/")[0] not in {'application', 'image'}

        fn = obj.name
        return utils.maybe_safe_return_file(obj.file.name, mime_type, req, download, fn)

    except FileNotFoundError:
        return HttpResponseNotFound()


class Attachment(View):

    def get_object(self, data: dict):
        try:
            Model = apps.get_model(data["model"])
            return Model.objects.get(pk=data["pk"])
        except Exception as e:
            logger.info("Attachment.get_object failed (%s, %s)",
                        data.get("model"), data.get("pk"), exc_info=True)
            raise exceptions.BadRequest(f"{type(e).__name__}: {e}") from e

    def get(self, req: HttpRequest):
        obj = self.get_object(req.GET)
        att = screenx_models.Attachment.get_attachments(obj)
        return JsonResponse({
            "results": [
                a.as_json() for a in att
            ]
        })

    def post(self, req: HttpRequest):
        obj = self.get_object(req.POST)
        try:
            for f in req.FILES.getlist("file"):
                screenx_models.Attachment.add_attachment(
                    obj, f,
                    attachment_type=req.POST.get("type", "")
                )
            return JsonResponse({
                "created": obj.as_json(False, False, False),
            })
        except Exception as e:
            logger.info("Attachment.post failed", exc_info=True)
            raise exceptions.BadRequest(f"{type(e).__name__}: {e}") from e

    def patch(self, req: HttpRequest):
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
            logger.info("Attachment.patch failed", exc_info=True)
            raise exceptions.BadRequest(f"{type(e).__name__}: {e}") from e

    def delete(self, req: HttpRequest):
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
            logger.info("Attachment.delete failed", exc_info=True)
            raise exceptions.BadRequest(f"{type(e).__name__}: {e}") from e

    def dispatch(self, request, *args, **kwargs):
        try:
            return super().dispatch(request, *args, **kwargs)
        except exceptions.BadRequest as e:
            return HttpResponseBadRequest(str(e))


class UserData(View):

    def item(self, name, *, user=None, type=None):
        """Get item path and is_dir flag"""
        if not user or not type:
            raise exceptions.BadRequest("Path or user and type must be given")
        ipath = user_data.targetpath(user, type, name)
        ipath_file = f"{ipath}.json"
        if os.path.exists(ipath_file):
            return ipath_file, False
        elif os.path.exists(ipath) and os.path.isdir(ipath):
            return ipath, True

        # compat: older versions did not have any name encoding scheme
        udir = os.path.dirname(ipath)
        if os.path.isdir(udir):
            udir_list = os.listdir(udir)
            if name in udir_list:
                return utils.join_path(udir, name), True
            if f"{name}.json" in udir_list:
                return utils.join_path(udir, f"{name}.json"), False
            raise exceptions.BadRequest(f"Item {name} does not exist. {udir}: {udir_list}")
        else:
            raise exceptions.BadRequest(f"User data directory {udir} does not exist")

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
        if name:
            path, isdir = self.item(name, user=req.user, type=dtype)
            if isdir:
                pass
            else:
                with open(path) as r:
                    return JsonResponse({
                        "data": json.load(r)
                    })
        udir = user_data.user_dir(req.user, dtype)
        res_compat = {
            k: v for k, v in user_data.list_keys(udir, encoded=False).items()
            if not k.startswith("ud:")
        }

        res_encoded = user_data.list_keys(udir, encoded=True, prefix="ud:")
        res = [*res_compat.keys(), *res_encoded.keys()]
        res.sort()
        return JsonResponse({"items": res})

    def put(self, req):
        data, _ = utils.parse_request_data(req)

        return self.save_data(req, data, True)

    def post(self, req):
        return self.save_data(req, req.POST)

    def save_data(self, req, data, overwrite=False):
        name = self.name(data)
        dtype = self.type(data)
        data = data.get("data")
        if data is None:
            return HttpResponseBadRequest("No data supplied")
        try:
            self.item(name, user=req.user, type=dtype)
            if not overwrite:
                return HttpResponseBadRequest(f"Name '{name}' already exist")
        except exceptions.BadRequest as e:
            logger.info("UserData.save_data: init returned: %s", e)
        path = f"{user_data.targetpath(req.user, dtype, name)}.json"
        try:
            data = json.loads(data)
            user_data.write_json_file(path, data)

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
            dtype = str(data["type"])
            old_name = str(data["oldName"])
            new_name = str(data["newName"])
            path, is_dir = self.item(old_name, user=req.user, type=dtype)
            try:
                self.item(new_name, user=req.user, type=dtype)
                return HttpResponseBadRequest(f"Name '{new_name}' already exists")
            except exceptions.BadRequest as e:
                logger.info("UserData.save_data: init returned: %s", e)
            new_path = user_data.targetpath(req.user, dtype, new_name)
            os.rename(path, f"{new_path}{'' if is_dir else '.json'}")
            return JsonResponse({
                "status": True,
            })

        except Exception as e:
            logger.warning("UserData.patch: returning exception as 400", exc_info=True)
            raise exceptions.BadRequest(e) from e

    def dispatch(self, request, *args, **kwargs):
        try:
            return super().dispatch(request, *args, **kwargs)
        except exceptions.BadRequest as e:
            return HttpResponseBadRequest(str(e))


class TagAutocompleteRes(TypedDict):
    name: str
    sount: int


def autocomplete_tags(
    model: screenx_models.models.Model, query: str, *,
    tag_filter: dict[str, str | int | float | bool] | None = None, ids: list[int] | None = None
) -> list[TagAutocompleteRes]:
    ct = ContentType.objects.get_for_model(model)
    # if ids:
    #     ids = json.loads(ids)
    params = {
        "taggit_taggeditem_items__content_type": ct,
        "name__icontains": query,
    }

    if tag_filter:
        # tag_filter = json.loads(tag_filter)
        fids = model.objects.filter(**tag_filter).values_list("pk")
        if ids:
            ids = list(set(ids) & set(fids))
        else:
            ids = fids

    if ids is not None:
        params["taggit_taggeditem_items__object_id__in"] = ids
    res = tg_models.Tag.objects.filter(
        **params
    ).annotate(count=Count("taggit_taggeditem_items")).values_list("name", "count").order_by(
        "name"
    )
    tags = []
    for name, count in res:
        tags.append(
            TagAutocompleteRes(
                name=name,
                count=count,
            )
        )
    return tags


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
        term = data.get("term", "")
        model = self.get_model(data)
        acf = data.get("filter")
        ids = data.get("ids")
        if ids:
            ids = json.loads(ids)
        if acf:
            acf = json.loads(acf)

        return JsonResponse({
            "tags": autocomplete_tags(model, term, tag_filter=acf, ids=ids),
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
    try:
        urls = json.loads(req.GET["urls"])
    except json.JSONDecodeError:
        return HttpResponseBadRequest()
    res: list[str | None] = []
    for u in urls:
        if isinstance(u, str):
            u = [u]  # noqa: PLW2901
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
            if val is None:
                screenx_models.UserSetting.objects.filter(key=key, user=req.user).delete()
                return JsonResponse({
                    "status": True,
                })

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
            logger.warning("SettingsView.post: returning exception as 400", exc_info=True)
            return JsonResponse({
                "status": False,
                "messages": str(e),
            })

    def get(self, req):
        try:
            return JsonResponse(
                screenx_models.UserSetting.objects.values_list("settings", flat=True).get(
                    user=req.user, key=req.GET["key"]
                )
            )
        except screenx_models.UserSetting.DoesNotExist:
            return JsonResponse({})


class ActivateView(views_users.ScreenxActivationView):

    app = "simpleForm"

    def init_data(self, *args, **kwargs):
        ret = super().init_data()
        ret["component"] = "activate"
        ret["label"] = "Activate user"
        return ret


class InviteView(views_users.ScreenxInviteView):

    app = "simpleForm"

    def init_data(self, *args, **kwargs):
        ret = super().init_data()
        ret["component"] = "invite"
        ret["label"] = "Invite users"
        return ret


def get_task_status(req, task_id):
    ar = AsyncResult(str(task_id))

    res = {
        "status": ar.status,
    }
    if ar.ready():
        if ar.status == "SUCCESS":
            tres = ar.result
            if "file" in tres:
                tres["url"] = req.build_absolute_uri(f"/task-download/{task_id}/{tres['file']}")
            res["result"] = tres
        else:
            res["result"] = {"errors": [str(ar.result)]}
        res["date"] = ar.date_done.isoformat()
    try:
        return JsonResponse(res)
    except Exception:
        logger.warning("get_task_status(%s) failed", task_id, exc_info=True)
        return JsonResponse({
            "status": False,
        })


@require_http_methods(["DELETE"])
def remove_async_task(req, task_id):
    task_id = str(task_id)
    ar = AsyncResult(task_id)
    ar.forget()
    dp = utils.join_path(tempfile.gettempdir(), "task-download", task_id)
    if os.path.exists(dp):
        shutil.rmtree(dp)
    return JsonResponse({
        "status": True,
    })


class ShreadSheetTest(ScreenxView):
    app = "spreadsheetTest"
