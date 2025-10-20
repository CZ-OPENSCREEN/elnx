import os
import shutil
# import time
import tempfile
import io
import requests
import json

import ffmpeg

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction

from screenx.celery import app
from screenx.models import Project
from screenx.utils import ImportFiles
from screenx.file_utils import join_path, sanitize_filename
from screenx.utils_settings import CustomSettings

from .utils_db import save_file
from .export import NotebookExport, ELNFormatExport
from .models import Collection, ZenodoUpload, Record
from .imports import NotebookImport
from .api.serializers import RecordFileSerializer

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
def import_eln_records(self, user_id, d, fn, import_args, project=None, collection=None):
    user = User.objects.get(pk=user_id)

    # first handle project and collection if present
    try:
        if project:
            project = Project.objects_all.get(pk=project)
            params = {"project": project, "fragment": True}
            if collection:
                collection = Collection.objects.get(pk=collection)
                params["collection"] = collection
        
        crate_path = os.path.join(d, fn)
        metadata_path = os.path.join(crate_path, "ro-crate-metadata.json")

        if not os.path.exists(metadata_path):
            return {
                "status": False,
                "message": "Missing ro-crate-metadata.json in ELN archive"
            }
        
        with open(metadata_path, "r", encoding="utf-8") as f:
            crate = json.load(f)

        graph = crate.get("@graph", [])
        datasets = [entry for entry in graph if entry.get("@type") == "Dataset"]

        created = 0
        warnings = []

        with transaction.atomic():
            for entry in datasets:
                name = entry.get("name") or "Untitled Record"
                text = entry.get("text", "")

                record = Record.objects.create(
                    name=name,
                    text=text,
                    created_by=user,
                    **params
                )
                created += 1
                # and save it

        return {
            "status": True,
            "messages": [f"Imported {created} record(s) from ELN archive."]
        }

    except Exception as e:
        return {
            "status": False,
            "messages": [f"Error during ELN import: {str(e)}"]
        }
    finally:
        if os.path.exists(os.path.join(d, fn)):
            shutil.rmtree(os.path.join(d, fn))

def convert_videos(files):
    res = []
    for fp in files:
        errors = []
        _, fn = os.path.split(fp)
        name, _ = os.path.splitext(fn)
        with tempfile.NamedTemporaryFile(
            prefix="screenx-video-convert-output_", suffix=".mp4"
        ) as tfres:
            try:
                probe = ffmpeg.probe(fp)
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
                ffmp_obj.run(quiet=True)
            except Exception:

                errors.append(f"An error occured during video conversion of file {fn}")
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
            res.append((fp, iores, errors))
    return res


@app.task()
def notebook_videos(fs, upload_params):

    fpaths = []
    tpaths = []
    fnames = dict()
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
            errors.append(err)
        else:
            rf = save_file(f, name=fnames[orig_path], **upload_params)
            res.append(RecordFileSerializer(rf, include=["thumbnails"]).data)

    return {"files": res, "errors": errors}

def publish_to_zenodo_task(upload_id, draft):
    upload = ZenodoUpload.objects.get(pk=upload_id)
    version = upload.version
    user = upload.user

    user_settings = user.settings.get("settings", {})
    zenodo_access_token = user_settings.get("zenodo_access_token")
    zenodo_api = getattr(settings, "ZENODO_API", None)

    if not zenodo_access_token:
        raise Exception("Missing Zenodo access token")
    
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

        if not draft:
            _publish_deposition(deposition_id, zenodo_api, params)

        upload.url = _create_upload_url(draft, deposition_id, zenodo_api)
        upload.save()
        return upload.url
    except Exception as e:
        raise Exception("Publishing failed: " + str(e))

def _create_deposition(zenodo_api, headers):
    r = requests.post(f"{zenodo_api}/deposit/depositions", params={}, json={}, headers=headers)
    if (r.status_code == 401 or r.status_code == 403):
        raise Exception("Zenodo access token is invalid or unauthorized")
    return r.json()

def _upload_files(bucket_url, files, headers):
    for f in files:
        file_path = f.file.path
        file_name = f.name

        with open(file_path, "rb") as fp:
            r = requests.put(f'{bucket_url}/{file_name}', data=fp, headers={**headers, "Content-Type": "application/octet-stream"})
            r.raise_for_status()

def _add_metadata(upload, deposition_id, zenodo_api, params):
    metadata = _create_metadata(upload)
    r = requests.put(
		f"{zenodo_api}/deposit/depositions/{deposition_id}",
		params=params,
		json={"metadata": metadata}
	)
    r.raise_for_status()

def _create_metadata(upload):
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
            message = "Metadata submission failed with status 400"
        raise Exception(f"Metadata error: {message}")
    r.raise_for_status()
    return r.json()

def _create_upload_url(draft, deposition_id, zenodo_api):
    base_url = zenodo_api.replace('/api/', '')
    path = 'uploads' if draft else 'records'
    return f"{base_url}/{path}/{deposition_id}"


