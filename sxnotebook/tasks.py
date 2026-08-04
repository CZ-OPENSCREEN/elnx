from typing import Iterable, NamedTuple, Mapping
import logging
import os
import shutil
# import time
import subprocess
import tempfile
import io
import requests
import json

import ffmpeg, ffmpeg._utils

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction

from screenx.bubblewrap_helper import bubblewrap
from screenx.celery import app
from screenx.models import Project
from screenx.utils import ImportFiles
from screenx.file_utils import join_path, sanitize_filename
from screenx.utils_settings import CustomSettings

from .utils_db import save_file, get_root_collection_name
from .export import NotebookExport, ELNFormatExport
from .models import Collection, ZenodoUpload
from .imports import NotebookImport, ELNNotebookImport
from .api.serializers import RecordFileSerializer

logger = logging.getLogger(__name__)

User = get_user_model()

user_settings = CustomSettings()
user_settings.add_section("zenodo", "Zenodo Integration")

def export_name(ids, extension):
    return f"notebook_export_{sanitize_filename('-'.join([str(i) for i in ids]), max_len=192)}{extension}"

# def archive_notebooks(self, ids, url_template, notebook_project_url):
@app.task(bind=True)
def archive_notebooks(self, ids, notebook_project_url, format):
    export_classes = {
        'eln': ELNFormatExport,
        'zip': NotebookExport,
    }
    export_class = export_classes.get(format, NotebookExport)
    ne = export_class(ids, notebook_project_url)

    res = ne.run()
    res.seek(0)
    rd = join_path(tempfile.gettempdir(), "task-download", self.request.id)
    os.makedirs(rd, exist_ok=True)
    name = export_name(ids, extension=f".{format}")
    fp = join_path(rd, name)
    with open(fp, "wb") as w:
        w.write(res.read())

    return {
        # "url": url_template.replace("__task_id__", self.request.id).replace("__name__", name)
        "file": name,
    }

@app.task(bind=True)
def import_records(self, user_id, d, fn, import_args, project=None, collection=None):
    # tmp = getattr(settings, "CELERY_TMP", None)
    # if not tmp:
    #     tmp = tempfile.gettempdir()
    # print(tmp, d)
    # print(d, fn)
    user = User.objects.get(pk=user_id)
    i = ImportFiles(user)
    import_dir = None
    try:
        if project:
            project = Project.objects_all.get(pk=project)
            params = {"project": project, "fragment": True}
            if collection:
                collection = Collection.objects.get(pk=collection)
                params["collection"] = collection
        else:
            params = {}
        imp = NotebookImport(user=user, **params)
        imp.name = f"notebook-task-{self.request.id}"
        status, msgs = imp.file_check(join_path(d, fn))
        if not status:
            return {
                "status": False, "messages": msgs
            }
        else:
            i.upload_dir(
                join_path(d, fn),
                imp.name,
                msgs,
                fn
            )
            import_dir = i.type_dir(imp.name)
            imp.import_files = i

            # status = True
            # data = {"messages": ["test"]}
            # time.sleep(5)
            with transaction.atomic():
                _, ress = imp.run(i.type_dir(imp.name), **import_args)

            status, fn, data = ress[0]

            if status:
                i.complete(imp.name, [(fn, data)])
            messages = []
            if status:
                for w in data.get("warnings") or []:
                    messages.append(f"Warning: {w}")
                for m in data.get("messages") or []:
                    messages.append(m)

            return {
                "status": status, "messages": messages
            }
    except Exception as e:
        raise
        return {
            "status": False, "messages": [str(e)]
        }
    finally:
        if import_dir:
            shutil.rmtree(import_dir)

@app.task(bind=True)
def import_eln_records(self, user_id, crate_path, project=None, collection=None):
    user = User.objects.get(pk=user_id)

    try:
        if project:
            project = Project.objects_all.get(pk=project)
            params = {"project": project, "fragment": True}
            if collection:
                collection = Collection.objects.get(pk=collection)
            else:
                try:
                    collection = Collection.objects.get(project=project, parent__isnull=True)
                except Collection.DoesNotExist:
                    collection = Collection.objects.create(
                        name = get_root_collection_name(project.pk),
                        project = project
                    )
                params["collection"] = collection
        else:
            params = {}

        eln_imp = ELNNotebookImport(user=user, **params)
        eln_imp.name = f"notebook-task-{self.request.id}"
        errors = eln_imp.check_eln(crate_path)
        if errors:
            return {
                "status": False,
                "messages": errors
            }

        with transaction.atomic():
            eln_imp.import_eln_crate(crate_path)

        return {
            "status": True,
            "messages": [f"Successfully imported ELN archive."]
        }

    except Exception as e:
        logger.warning("ELN import error (user=%s, crate_path=%s, project=%s, collection=%s)",
                       user_id, crate_path, project, collection, exc_info=True)
        return {
            "status": False,
            "messages": [f"ELN import error: {e}"]
        }
    finally:
        shutil.rmtree(crate_path, ignore_errors=True)


# stolen from ffmpeg-python, but uses bubblewrap
# the library seems unmaintained, so PR would take too long and at least they won't break their private API
def ffprobe(filename: str, cmd: Iterable[str] = ('ffprobe',), **kwargs):
    """Run ffprobe on the specified file and return a JSON representation of the output.

    Raises:
        :class:`ffmpeg.Error`: if ffprobe returns a non-zero exit code,
            an :class:`Error` is returned with a generic error message.
            The stderr output can be retrieved by accessing the
            ``stderr`` property of the exception.
    """
    args = [*cmd, '-show_format', '-show_streams', '-of', 'json']
    args += ffmpeg._utils.convert_kwargs_to_cmd_line_args(kwargs)
    args += [filename]

    args = bubblewrap(args, replace_paths_ro=[filename])

    p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    out, err = p.communicate()
    if p.returncode != 0:
        raise Exception(f"ffprobe\nstdout: {out}\nstderr: {err}")
    return json.loads(out.decode('utf-8'))


class VideoConvertResult(NamedTuple):
    file_path: str
    data: io.BytesIO
    errors: list[str]

def convert_videos(files: Iterable[str]) -> list[VideoConvertResult]:
    res: list[VideoConvertResult] = []
    for fp in files:
        errors = []
        _, fn = os.path.split(fp)
        name, _ = os.path.splitext(fn)
        with tempfile.NamedTemporaryFile(
            prefix="screenx-video-convert-output_", suffix=".mp4"
        ) as tfres:
            try:
                probe = ffprobe(fp)
                vs = None
                pad = False
                for s in probe["streams"]:
                    if s["codec_type"] == "video":
                        vs = s
                        break
                if vs:
                    # if one dimension if not divisible by 2, scale it a little
                    # otherwise we got an error
                    w, h = vs["width"], vs["height"]
                    if w % 2 != 0 or h % 2 != 0:
                        pad = True
                duration = float(probe["format"]["duration"])
                ffmp_obj = (
                    ffmpeg
                    .input(fp)
                )
                if pad:
                    ffmp_obj = ffmp_obj.filter("pad", "ceil(iw/2)*2", "ceil(ih/2)*2")
                ffmp_obj = ffmp_obj.output(
                    tfres.name,
                    **{"bufsize": "1M", "maxrate": int((1024**2 * 30 * 8) / duration)},
                ).global_args("-y")

                bwrap_cmd = bubblewrap(['ffmpeg'], mount_writable=[tfres.name], mount_ro=[fp])
                ffmp_obj.run(quiet=True, cmd=bwrap_cmd)
            except Exception as e:
                logger.warning("An error occurred during video conversion of file %s", fn, exc_info=e)

                errors.append(f"An error occurred during video conversion of file {fn}")
                continue

            tfres.seek(0)
            res_size = os.path.getsize(tfres.name)
            if res_size > 1024**2 * 30:
                # print(res_size / (1024**2))
                errors.append(
                    f"File {fn} after conversion still exceeds file size limit of 25 MB"
                )
            # else:
            iores = io.BytesIO(tfres.read())
            iores.name = f"{name}.mp4"
            iores.content_type = "video/mp4"
            res.append(VideoConvertResult(fp, iores, errors))
    return res


@app.task()
def notebook_videos(fs, upload_params):

    fpaths = []
    tpaths = []
    fnames: dict[str, str] = {}
    for tpath, fn, name, ft in fs:
        tpaths.append(tpath)
        fpath = join_path(tpath, fn)
        fpaths.append(fpath)
        fnames[fpath] = name

    files = convert_videos(fpaths)

    for tp in tpaths:
        shutil.rmtree(tp)

    res = []
    errors = []
    for orig_path, f, err in files:
        if err:
            errors.append(err)  # TODO: errors should be list[list[str]]??
        else:
            rf = save_file(f, name=fnames[orig_path], **upload_params)
            res.append(RecordFileSerializer(rf, include=["thumbnails"]).data)

    return {"files": res, "errors": errors}

def publish_to_zenodo_task(upload_id: int, sandbox: bool) -> str:
    upload = ZenodoUpload.objects.get(pk=upload_id)
    version = upload.version
    user = upload.user

    zenodo_api, zenodo_access_token = _get_zenodo_api_and_token(sandbox, user)

    headers = {
        "Authorization": f"Bearer {zenodo_access_token}"
    }
    params = {
        "access_token": zenodo_access_token
    }

    try:
        deposition = _create_deposition(zenodo_api, headers)
        deposition_id = deposition["id"]
        bucket_url = deposition["links"]["bucket"]

        _upload_files(bucket_url, version.files.all(), headers)

        _add_metadata(upload, deposition_id, zenodo_api, params)

        draft = upload.draft
        if not draft:
            _publish_deposition(deposition_id, zenodo_api, params)

        upload.url = _create_upload_url(draft, deposition_id, zenodo_api)
        upload.save()
        return upload.url
    except Exception as e:
        raise Exception("Publishing failed: " + str(e)) from e

def _get_zenodo_api_and_token(sandbox: bool, user: User) -> tuple[str, str]:
    user_settings = user.settings.get("settings", {})
    if sandbox:
        api = settings.ZENODO_SAND_API
        access_token = user_settings.get("zenodo_sand_access_token")
    else:
        api = settings.ZENODO_API
        access_token = user_settings.get("zenodo_access_token")

    kind = "SANDBOX" if sandbox else "OFFICIAL"
    if not access_token:
        raise Exception(f"Missing {kind} Zenodo access token")

    return api, access_token

def _create_deposition(zenodo_api: str, headers: Mapping[str, str]):
    r = requests.post(f"{zenodo_api}/deposit/depositions", params={}, json={}, headers=headers)
    if r.status_code in {401, 403}:
        raise Exception("Zenodo access token is invalid or unauthorized")
    return r.json()

def _upload_files(bucket_url, files, headers):
    for f in files:
        file_path = f.file.path
        file_name = f.name

        with open(file_path, "rb") as fp:
            r = requests.put(f'{bucket_url}/{file_name}', data=fp, headers={**headers, "Content-Type": "application/octet-stream"})
            r.raise_for_status()

def _add_metadata(upload: ZenodoUpload, deposition_id, zenodo_api: str, params):
    metadata = _create_metadata(upload)
    r = requests.put(
        f"{zenodo_api}/deposit/depositions/{deposition_id}",
        params=params,
        json={"metadata": metadata},
    )
    r.raise_for_status()

def _create_metadata(upload: ZenodoUpload):
    metadata = {
        "title": upload.title,
        "upload_type": upload.upload_type,
        "description": upload.description,
        "access_right": upload.access_right,
        "creators": upload.creators,
    }
    return {**metadata, **upload.extra_metadata}

def _publish_deposition(deposition_id, zenodo_api, params):
    r = requests.post(
        f"{zenodo_api}/deposit/depositions/{deposition_id}/actions/publish",
        params=params,
    )
    # mainly to catch wrong DOIs
    if r.status_code == 400:
        try:
            error_data = r.json()
            errors = error_data.get("errors", [])
            message = "; ".join(f"{e.get('field', 'unknown')} {e.get('message', '')}" for e in errors)
        except Exception:
            logger.warning("Failed to parse Zenodo API 400 response", exc_info=True)
            message = "Metadata submission failed with status 400"
        raise Exception(f"Metadata error: {message}")
    r.raise_for_status()
    return r.json()

def _create_upload_url(draft: bool, deposition_id, zenodo_api: str):
    base_url = zenodo_api.replace('/api/', '')
    path = 'uploads' if draft else 'records'
    return f"{base_url}/{path}/{deposition_id}"
