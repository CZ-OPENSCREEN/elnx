import datetime
import os
import shutil

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from django_utils.middleware import set_current_user
from celery.result import AsyncResult

from . import views_cryo
from .celery import app
from .utils import ImportFiles


User = get_user_model()


@app.task(bind=True)
def upload_file(self, user_id, type, path, content_type, params, filename=None):
    print(path)
    from .imports import get_import_cls
    user = User.objects.get(pk=user_id)
    set_current_user(user)
    import_obj = get_import_cls(type)()
    if filename is None:
        _, filename = os.path.split(path)
    i = ImportFiles(user)
    i.write_meta(type, filename, {"async": self.request.id, "content_type": content_type})
    if os.path.isdir(path):
        status, msg = import_obj.file_check(path, params)
        if status:
            i.upload_dir(path, import_obj.name, msg, filename)
        else:
            shutil.rmtree(path)
    else:
        dn, _ = os.path.split(path)
        with open(path, "rb") as of:
            of.content_type = content_type
            status, msg = import_obj.file_check(of, params)
            if status:
                of.seek(0)
                i.upload(of, import_obj.name, msg)
                shutil.rmtree(dn)
                return {"status": True, "filename": filename, "result": msg}
        shutil.rmtree(dn)
    if status:
        return {"status": True, "filename": filename, "result": msg}
    else:
        if isinstance(msg, list):
            msg = {
                "errors": msg
            }
        msg["status"] = False
        return msg


@app.task(bind=True)
@transaction.atomic
def import_files(self, user_id, type, params):
    from .imports import get_import_cls
    user = User.objects.get(pk=user_id)
    set_current_user(user)
    i = ImportFiles(user)
    obj = get_import_cls(type)()
    imported = []
    imported_res = []
    messages = []
    errors = []
    prev_import = i.get_meta(obj.name).get("async")
    if prev_import:
        ar = AsyncResult(prev_import)
        if ar.ready():
            ar.forget()
        elif ar.status != 'PENDING':
            return {
                "imported": [],
                "errors": ["Another running import detected"],
                "messages": [],
            }

    i.update_meta(obj.name, data={"importing": True, "async": self.request.id})

    # if isinstance(obj, ImportBase):
    obj.import_files = i
    try:
        msgs, results = obj.run(i.type_dir(obj.name), user=user, **params)
        msgs = msgs if isinstance(msgs, dict) else {}
        messages = msgs.get("messages") or []
        errors = msgs.get("errors") or []
        for status, fn, res in results:
            if status:
                imported.append((fn, res))
                if isinstance(res, list):
                    res = {"messages": res}
                fm = i.get_meta(obj.name, fn)
                if "async" in fm:
                    AsyncResult(fm["async"]).forget()
                imported_res.append({
                    "filename": fn,
                    "messages": res.get('messages') or [],
                    "warnings": res.get('warnings') or [],
                })
            else:
                if isinstance(res, dict):
                    res = res.get("errors") or []
                i.update_meta(
                    obj.name,
                    fn,
                    {"import": {"errors": res or []}}
                )
    except Exception as e:
        errors = [f"Error: {str(e)}"]
        raise
        # imported_res = []
        # messages = []
    finally:
        i.update_meta(obj.name, data={"importing": False})
    if imported:
        i.complete(obj.name, imported)

    return {
        "imported": imported_res,
        "errors": errors,
        "messages": messages,
        # "files": i.get_all(),
    }


@app.task(ignore_results=True)
def refresh_cryobase_tokens():
    refresh_period = datetime.timedelta(seconds=settings.CRYOBASE_REFRESH_PERIOD - 600)
    now = timezone.now()
    for user in User.objects.filter(username="vorsilam"):
        s = user.settings.get("settings", {})
        c = s.get("cryobase", {})
        if c:
            valid = datetime.timedelta(seconds=int(c.get("expires_in")) - 600)
            obtained = datetime.datetime.fromisoformat(c.get("token_obtained"))
            if now + refresh_period < obtained + valid:
                views_cryo.refresh_cryobase_tokens(user)
