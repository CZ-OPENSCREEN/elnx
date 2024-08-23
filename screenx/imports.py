import abc
import shutil
import zipfile
import tarfile
import json
import os
import tempfile
# from typing import Iterator, BinaryIO
# from contextlib import ExitStack

from django.apps import apps
from django.utils import timezone
# from django.views.generic import TemplateView
from django.http import HttpResponseBadRequest, JsonResponse
# from django.conf import settings
# from django.contrib.messages import success as msgs
from django.core.files import uploadedfile

from screenx.views import ScreenxView
from .utils import ImportFiles


def walk_dir(d):
    res = []
    for f in os.listdir(d):
        path = os.path.join(d, f)
        if os.path.isfile(path):
            res.append(path)
        elif os.path.isdir(path):
            res.extend(walk_dir(path))
    return res


IMPORTS = []


def register_import(i):
    IMPORTS.append(i)
    return i


# class ScreenxImport(abc.ABC):

#     @abc.abstractmethod
#     def name(self):
#         pass

#     @abc.abstractmethod
#     def label(self):
#         pass

#     @abc.abstractmethod
#     def component(self):
#         pass

#     permissions = None
#     separate_files = True
#     extract_archive = False
#     archive_file_used = None
#     ignore_subfolders = False
#     import_from_fileimport = False

#     def __init__(self):
#         self.now = timezone.now()

#     def file_check(self, of, *args):
#         return True, {}

#     def post_import_check(self):
#         return True, []

#     def run(self, file, **params):
#         raise NotImplementedError()

#     def run_with_fileimport(self, fileimport, **params):
#         raise NotImplementedError()

#     @classmethod
#     def config(cls):
#         return {
#             "name": cls.name,
#             "label": cls.label,
#             "component": cls.component,
#             "app": apps.get_containing_app_config(cls.__module__).name,
#         }


class ImportBase(abc.ABC):

    def __init__(self):
        self.now = timezone.now()

    @abc.abstractmethod
    def name(self):  # -> str:
        """Unique import name"""
        pass

    @abc.abstractmethod
    def label(self):  # -> str:
        """Import label to display"""
        pass

    @abc.abstractmethod
    def component(self):  # -> str:
        """Import VUE component to use"""
        pass

    permissions = None  # a tuple of permission(s) to check the user for
    extract_archive = False  # automatically extract archive files
    import_files = None  # ImportFiles instance

    def file_check(self, file, *args):  # -> tuple[bool, dict | list]:
        """
        Check each imported file separately
        @file - OpenedFile instance

        return (status::bool, data::dict)

        e.g.:
        return True {'messages': ['All OK''], warnings: ['Not really']}
        return False, ['An error occured']

        or

        return False, {'errors': ['An error occured']}
        """
        return True, {}

    def run(
        self, directory: str, **params
    ):
        #         -> tuple[
        #     dict,
        #     list[
        #         tuple[bool, str, dict]
        #     ]
        # ]:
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

    def get_file_meta(self, fn):
        """
        Returns metadata from given file name
        """
        return self.import_files.get_meta(self.name, fn)

    def get_files(self, directory: str):
        # -> Iterator[
        #     tuple[BinaryIO | str, str, bool]
        # ]:
        """
        Utility function to iterate over imported files and directories

        @directory::str - work directory

        return itertor: (
            opened_file or direcftory (extracted archive),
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
        #     fp = os.path.join(directory, f)
        #     if os.path.isdir(fp):
        #         yield fp, True
        #     else:
        #         with open(fp, "rb") as r:
        #             yield r, f, False

    def flat_files(self, directory: str):  # -> list[str]:
        """Returns all files from directory as flat list"""
        return walk_dir(directory)


def get_imports():
    imports = IMPORTS
    # import_list = getattr(settings, "SCREENX_IMPORT_LIST", None)
    # if import_list:
    #     imports = []
    #     name_map = {i.name: i for i in IMPORTS}
    #     for i in settings.SCREENX_IMPORT_LIST:
    #         if i in name_map:
    #             imports.append(name_map[i])
    return imports


class Import(ScreenxView):
    # template_name = "base.html"
    app = "import"
    title = "Import"

    def init_data(self):
        user = self.request.user
        i = ImportFiles(user)
        return {
            **super().init_data(),
            "uploadFiles": i.get_all() or {},
            "imports": [
                si.config() for si in get_imports()
                if not si.permissions or user.has_perms(si.permissions)
            ]
        }

    # def get_context_data(self, **kwargs):
    #     res = super().get_context_data(**kwargs)
    #     res["bundle"] = "import"
    #     i = ImportFiles(self.request.user)
    #     res["js_data"] = {
    #         "upload_files": json.dumps(i.get_all() or {}),
    #         "imports": [si.config() for si in settings.SCREENX_IMPORT]
    #     }
    #     return res

    def import_files(self, user, obj, params):
        i = ImportFiles(user)
        imported = []
        imported_res = []
        messages = []
        errors = []
        i.update_meta(obj.name, data={"importing": True})

        # if isinstance(obj, ImportBase):
        obj.import_files = i
        try:
            msgs, results = obj.run(i.type_dir(obj.name), **params)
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
            # raise
            errors = [f"Error: {str(e)}"]
            imported_res = []
            messages = []
        finally:
            i.update_meta(obj.name, data={"importing": False})
        # else:

        #     try:
        #         if obj.import_from_fileimport:
        #             status, res = obj.run_with_fileimport(i, **params)
        #             if status:
        #                 messages = res.get("messages") or []
        #                 i.complete(obj.name, res["files"], obj.archive_file_used)
        #                 # imported_res.extend(res["files"])
        #             else:
        #                 errors = res.get("errors") or []
        #         elif obj.separate_files:
        #             for fn, fp in i.get_files(obj.name):
        #                 meta = i.get_meta(obj.name, fn)
        #                 with open(fp, "rb") as o:
        #                     o.content_type = meta.get("content_type")
        #                     status, msg = obj.run(o, **params)
        #                     if status:
        #                         imported.append((fn, {"messages": msg}))
        #                         imported_res.append({
        #                             "filename": fn,
        #                             "messages": msg,
        #                         })
        #                     else:
        #                         i.update_meta(obj.name, fn, {"import": {"errors": msg}})
        #         else:
        #             with ExitStack() as stack:
        #                 files = [
        #                     (fn, stack.enter_context(open(fp, "rb")))
        #                     for fn, fp in i.get_files(obj.name)
        #                 ]
        #                 status, res = obj.run(files, **params)

        #                 if status:
        #                     messages = res.get("messages") or []
        #                     for f in res["files"]:
        #                         fn = f["filename"]
        #                         msg = f.get("messages") or []
        #                         imported.append((fn, {"messages": msg}))
        #                         imported_res.append({
        #                             "filename": fn,
        #                             "messages": msg,
        #                         })

        #                 else:
        #                     errors = res.get("errors") or []
        #                     for f in res["files"]:
        #                         if not f["status"]:
        #                             i.update_meta(
        #                                 obj.name,
        #                                 f["filename"],
        #                                 {"import": {"errors": f.get("errors") or []}}
        #                             )
        #     except Exception as e:
        #         errors = [f"Error: {str(e)}"]
        #         imported_res = []
        #         messages = []
        #     finally:
        #         i.update_meta(obj.name, data={"importing": False})
        if imported:
            i.complete(obj.name, imported)

        return JsonResponse({
            "imported": imported_res,
            "errors": errors,
            "messages": messages,
            "files": i.get_all(),
        })
        # else:
        #     transaction.savepoint_rollback(savepoint)
        #     return JsonResponse({
        #         "errors": msgs,
        #         "files": i.get_all(),
        #     })

    def upload_file(self, user, obj, of, params):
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

                    # # if the content is a single directory, use it as a base
                    # ld = os.listdir(directory)
                    # if len(ld) == 1 and os.path.isdir(ld[0]):
                    #     directory = os.path.join(directory, ld[0])
                    i = ImportFiles(user)
                    # if isinstance(obj, ImportBase):
                    status, f_msg = obj.file_check(directory, params)
                    # else:
                    #     with ExitStack() as stack:
                    #         flat_files = walk_dir(directory)
                    #         files = []
                    #         for f in flat_files:
                    #             fn = os.path.split(f)[1]
                    #             files.append((fn, stack.enter_context(open(f, "rb"))))
                    #         # files = [
                    #         #     (fn, stack.enter_context(open(os.path.join(directory, fn), "rb")))
                    #         #     for fn in os.listdir(directory)
                    #         # ]
                    #         status, f_msg = obj.file_check(files, i, params)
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
                    if os.path.exists(directory):
                        shutil.rmtree(directory)
            # # TODO separate_files doesn't work with archives, file check will get two types of "of"
            # elif getattr(obj, "separate_files", None) is False:
            #     status, msg = obj.file_check([(of.name, of)], params)
            # else:
            status, msg = obj.file_check(of, params)
        except Exception as e:
            # raise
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

    def post(self, req):
        itype = req.POST.get("importType")
        i = ImportFiles(req.user)
        if i.get_meta(itype).get("importing", False):
            JsonResponse({
                "errors": ["Import is in progress"],
            })
        importCls = None
        for si in IMPORTS:
            if si.name == itype:
                importCls = si
                break
        if not importCls:
            return HttpResponseBadRequest(f"Invalid import type '{itype}'")
        import_obj = importCls()

        params = json.loads(req.POST.get("params", "{}"))
        if req.POST.get("import"):
            return self.import_files(req.user, import_obj, params)
        else:
            return self.upload_file(req.user, import_obj, req.FILES["file"], params)

    def delete(self, req):
        data = json.loads(req.body)
        i = ImportFiles(req.user)
        itype = data["importType"]
        if not i.get_meta(itype).get("importing", False):
            i.delete(data["fileName"], itype)
            return JsonResponse({})

        else:
            return JsonResponse({
                "errors": ["Import is in progress"],
                "files": i.get_all()
            })

    @staticmethod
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
                        tar.extract(zip_info, output_dir)
                else:
                    tar.extractall(output_dir)
        else:
            raise Exception("Only zip/gtar archives can be extracted")

        if delete and isinstance(path, uploadedfile.TemporaryUploadedFile):
            os.remove(path.temporary_file_path())

        return output_dir
