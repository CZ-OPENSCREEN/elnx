import abc
import logging
import shutil
import zipfile
import tarfile
import json
import os
import tempfile
from typing import Literal, Iterator, BinaryIO, NotRequired, Sequence, Any
from typing_extensions import TypedDict
# from contextlib import ExitStack

from django.apps import apps
from django.utils import timezone
# from django.views.generic import TemplateView
from django.http import HttpRequest, HttpResponseBadRequest, HttpResponseForbidden, JsonResponse
from django.core.exceptions import BadRequest
# from django.conf import settings
# from django.contrib.messages import success as msgs
from django.core.files import uploadedfile
from celery.result import AsyncResult
from django.conf import settings
from django.db import transaction

from screenx.views import ScreenxView
from .utils import ImportFiles
from .file_utils import join_path
from . import tasks

logger = logging.getLogger("screenx.import")

def walk_dir(d: str) -> list[str]:
    res = []
    for f in os.listdir(d):
        path = join_path(d, f)
        if os.path.isfile(path):
            res.append(path)
        elif os.path.isdir(path):
            res.extend(walk_dir(path))
    return res


class InvalidImportError(BadRequest): pass

IMPORTS = []


def register_import(i):
    IMPORTS.append(i)
    return i


def get_import_cls(type) -> type['ImportBase']:
    for si in IMPORTS:
        if si.name == type:
            return si
    raise InvalidImportError(f"Invalid import type: {type!r}")


class ImportErrorMessages(TypedDict):
    errors: NotRequired[list[str]]
    warnings: NotRequired[list[str]]

class ImportOkMessages(TypedDict, extra_items=Any):
    warnings: NotRequired[list[str]]
    messages: NotRequired[list[str]]

type ImportRunResult = tuple[
    ImportErrorMessages,
    Sequence[tuple[bool, str, ImportOkMessages | list[str]]]
]

class ImportBase(abc.ABC):

    def __init__(self, request: HttpRequest | None = None):
        self.now = timezone.now()
        self.request = request

    @property
    @abc.abstractmethod
    def name(self) -> str:
        """Unique import name"""

    @property
    @abc.abstractmethod
    def label(self) -> str:
        """Import label to display"""

    @property
    @abc.abstractmethod
    def component(self) -> str:
        """Import VUE component to use"""

    permissions: tuple[str, ...] | None = None  # a tuple of permission(s) to check the user for
    extract_archive = False  # automatically extract archive files
    import_files: ImportFiles | None = None  # ImportFiles instance

    def file_check(self, file: BinaryIO | str, params: dict[str, Any]) \
            -> tuple[bool, ImportErrorMessages | ImportOkMessages | list[str]]:
        """
        Check each imported file separately
        @file - OpenedFile instance

        return (status::bool, data::dict)

        e.g.:
        return True {'messages': ['All OK''], warnings: ['Not really']}
        return False, ['An error occurred']

        or

        return False, {'errors': ['An error occurred']}
        """
        return True, {}

    # @abc.abstractmethod  # TODO: ELN import doesn't implement run, whaaa?
    def run(
        self, directory: str, **params
    ) -> ImportRunResult:
        """
        Main method that should actually import the data.
        !!! Please use self.get_files method(directory) to iterate the import files
        So you don't mess up metafiles

        @directory::str - working directory

        return (global_messages::dict, per_file_result::tuple)

        e.g.

        return {messages: ["All done!"]}, [
            (True, 'file_1.csv', {'messages': ['Imported 123 objects']}),
            (False, 'file_2.csv', {'warnings': ['No data']}),
        ]
        """
        raise NotImplementedError()

    @classmethod
    def config(cls):
        return {
            "name": cls.name,
            "label": cls.label,
            "component": cls.component,
            "app": apps.get_containing_app_config(cls.__module__).name,
        }

    def get_file_meta(self, fn: str):
        """
        Returns metadata from given file name
        """
        return self.import_files.get_meta(self.name, fn)

    def get_files(self, directory: str) \
        -> Iterator[
            tuple[str, str, Literal[True]] | tuple[BinaryIO, str, Literal[False]]
        ]:
        """
        Utility function to iterate over imported files and directories

        @directory::str - work directory

        return itertor: (
            opened_file or directory (extracted archive),
            file or dir name,
            is_directory flag
        )
        """
        for fn, fp in self.import_files.get_files(self.name):
            if os.path.isdir(fp):
                yield fp, fn, True
            else:
                with open(fp, "rb") as o:
                    yield o, fn, False
        # for f in os.listdir(directory):
        #     fp = join_path(directory, f)
        #     if os.path.isdir(fp):
        #         yield fp, True
        #     else:
        #         with open(fp, "rb") as r:
        #             yield r, f, False

    def flat_files(self, directory: str) -> list[str]:
        """Returns all files from directory as flat list"""
        return walk_dir(directory)

    def extra_params(self):
        return {}


def get_imports():
    imports = IMPORTS
    import_list = getattr(settings, "SCREENX_IMPORT_LIST", None)
    if import_list:
        imports = []
        name_map = {i.name: i for i in IMPORTS}
        for i in settings.SCREENX_IMPORT_LIST:
            if i in name_map:
                imports.append(name_map[i])
    return imports


def extract_archive(
    path, filename=None, output_dir=None, delete=True, ignore_subfolders=False
):
    """
    Automatically extracts zip or tar archive

    :param path: path to the archive
    :param filename: has to be specified in case the filename from path is not real
        (e.g. uploaded to server in form tmpxyz.upload), otherwise zip file won't be recognized
    :param output_dir: path to folder where the archive should be extracted,
        if not specified will be created by tempfile
    :param delete: if the original file should be deleted
    :return: output_dir
    """
    filename = filename if filename else os.path.basename(path)
    filename_split = os.path.splitext(filename)
    if len(filename_split) > 1:
        fn, ext = os.path.splitext(filename)
        ext = ext.lower()

    output_dir = output_dir if output_dir else tempfile.mkdtemp()
    if ext == ".zip":
        with zipfile.ZipFile(path, 'r') as zip_ref:
            if ignore_subfolders:
                for zip_info in zip_ref.infolist():
                    if zip_info.filename[-1] == '/':
                        continue
                    zip_info.filename = os.path.basename(zip_info.filename)
                    zip_ref.extract(zip_info, output_dir)
            else:
                zip_ref.extractall(output_dir)
    elif tarfile.is_tarfile(path):
        with tarfile.open(fileobj=path) as tar:
            if ignore_subfolders:
                for zip_info in tar.infolist():
                    if zip_info.filename[-1] == '/':
                        continue
                    zip_info.filename = os.path.basename(zip_info.filename)
                    tar.extract(zip_info, output_dir, filter='data')
            else:
                # filter=data prevents various path traversal attacks:
                # https://docs.python.org/3.12/library/tarfile.html#tarfile.data_filter
                tar.extractall(output_dir, filter='data')
    else:
        raise Exception("Only zip/gtar archives can be extracted")

    if delete and isinstance(path, uploadedfile.TemporaryUploadedFile):
        os.remove(path.temporary_file_path())

    return output_dir


class Import(ScreenxView):
    # template_name = "base.html"
    app = "import"
    title = "Import"

    def init_data(self, *args, **kwargs):
        user = self.request.user
        # i = ImportFiles(user)
        return {
            **super().init_data(),
            # "uploadFiles": i.get_all(meta_only=True) or {},
            "importAsync": settings.IMPORT_ASYNC,
            "imports": [
                si.config() for si in get_imports()
                if not si.permissions or user.has_perms(si.permissions)
            ]
        }

    def get(self, req):
        if "type" in req.GET:
            itype = req.GET["type"]
            i = ImportFiles(req.user)
            dm = i.get_meta(itype)
            return JsonResponse({
                "files": i.get_all(itype, meta_only=True).get(itype) or [],
                "meta": dm,
            })
        return super().get(req)

    def import_files(self, user, obj: ImportBase, params):
        i = ImportFiles(user)
        imported = []
        imported_res = []
        messages = []
        errors = []
        i.update_meta(obj.name, data={"importing": True})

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
            logger.exception("Error while importing %s:\nparams: %s\n%s", obj.name, params, e)
            # raise
            errors = [f"Error: {str(e)}"]
            imported_res = []
            messages = []
        finally:
            i.update_meta(obj.name, data={"importing": False})
        if imported:
            i.complete(obj.name, imported)

        return JsonResponse({
            "imported": imported_res,
            "errors": errors,
            "messages": messages,
            "files": i.get_all(),
        })

    def upload_file(self, user, obj: ImportBase, of, params):
        try:
            if (
                os.path.splitext(of.name)[1].lower() == ".zip"
                and obj.extract_archive
            ):

                directory = None
                try:
                    directory = self.extract_archive(
                        of, filename=of.name,
                        ignore_subfolders=getattr(obj, "ignore_subfolders", False)
                    )
                    if self.run_async:
                        ar = tasks.upload_file.delay(
                            user.pk, obj.name, directory, of.content_type, params, of.name
                        )
                        return JsonResponse({
                            "async": ar.id,
                        })

                    i = ImportFiles(user)
                    status, f_msg = obj.file_check(directory, params)

                    if isinstance(f_msg, list):
                        f_msg = {"messages" if status else "errors": f_msg}
                    msg = {
                        "extracted": True,
                        **f_msg
                    }
                    resp = JsonResponse(msg or {})
                    if status:
                        i.upload_dir(directory, obj.name, msg, of.name)
                    else:
                        resp.status_code = 400
                        resp.reason_phrase = "File parsing failed"
                    return resp
                finally:
                    if os.path.exists(directory) and not self.run_async:
                        shutil.rmtree(directory)
            _, ext = os.path.splitext(of.name)
            if of.content_type == "application/vnd.ms-excel" and ext.lower() == ".csv":
                # Windows sometimes like to hijack CSV files as Excel
                of.content_type = "text/csv"
            if self.run_async:
                tmpd = tempfile.mkdtemp()
                _, fn = os.path.split(of.name)
                fp = join_path(tmpd, fn)
                with open(fp, "wb") as w:
                    w.write(of.read())
                # with tempfile.NamedTemporaryFile(delete_on_close=False, delete=False) as of:
                #     of.write(of.read())
                #     pth = of.name
                ar = tasks.upload_file.delay(
                    user.pk, obj.name, fp, of.content_type, params
                )
                return JsonResponse({
                    "async": ar.id,
                })
            status, msg = obj.file_check(of, params)
        except Exception as e:
            logger.warning("Import file_check failed", exc_info=True)
            status = False
            msg = [str(e)]
        if status:
            i = ImportFiles(user)
            of.seek(0)
            i.upload(of, obj.name, msg)
            return JsonResponse(msg or {})
        else:
            # resp = HttpResponseBadRequest(json.dumps(msg), content_type="application/json")

            # temporary workaround to unify archive and file results
            if isinstance(msg, dict) and "errors" in msg:
                msg = msg["errors"]
            resp = JsonResponse({
                "errors": msg,
            })
            resp.status_code = 400
            resp.reason_phrase = "File parsing failed"
            return resp

    @transaction.atomic
    def post(self, req: HttpRequest):
        itype = req.POST.get("importType")
        self.run_async = bool(int(req.POST.get("async", "0"))) and False
        try:
            import_cls = get_import_cls(itype)
        except InvalidImportError as e:
            return HttpResponseBadRequest(str(e))
        import_obj = import_cls(self.request)

        if not req.user.has_perms(import_obj.permissions):
            return HttpResponseForbidden()

        i = ImportFiles(req.user)
        if i.get_meta(itype).get("importing", False):
            return JsonResponse({
                "errors": ["Import is in progress"],
            })
        # for si in IMPORTS:
        #     if si.name == itype:
        #         importCls = si
        #         break

        params = {**json.loads(req.POST.get("params", "{}")), **import_obj.extra_params()}
        if req.POST.get("import"):
            if self.run_async:
                ar = tasks.import_files.delay(req.user.pk, itype, params)
                return JsonResponse({
                    "async": ar.id
                })
            else:
                return self.import_files(req.user, import_obj, params)
        else:
            return self.upload_file(req.user, import_obj, req.FILES["file"], params)

    def delete(self, req):
        data = json.loads(req.body)
        ar = data.get("asyncResult")
        i = ImportFiles(req.user)
        itype = data["importType"]
        dm = i.get_meta(itype)
        if dm.get("importing"):
            return JsonResponse({"status": False, "errors": ["Task is running"]})
        if ar:
            if "async" in dm and dm["async"] == ar:
                ar_obj = AsyncResult(ar)
                if ar_obj.status == 'PENDING' or ar_obj.ready():
                    ar_obj.forget()
                    del dm["async"]
                    i.write_meta(itype, data=dm)

                return JsonResponse({"status": True})
        else:
            fn = data["fileName"]
            fm = i.get_meta(itype, fn)
            if "async" in fm:
                ar = AsyncResult(fm["async"])
                if ar.status == 'PENDING' or ar.ready():
                    ar.forget()
                else:
                    return JsonResponse({"status": False, "errors": ["Task is running"]})
            i.delete(fn, itype)

            return JsonResponse({"status": True})

        return JsonResponse({"status": True})

        # else:
        #     return JsonResponse({
        #         "errors": ["Import is in progress"],
        #         "files": i.get_all(),
        #         "status": False,
        #     })

    @staticmethod
    def extract_archive(*args, **kwargs):
        return extract_archive(*args, **kwargs)
