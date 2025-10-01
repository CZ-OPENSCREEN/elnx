import os
import shutil
# import time
import tempfile
import io

import ffmpeg

# from django.conf import settings
from django.contrib.auth import get_user_model
# from django.db import transaction

from screenx.celery import app
from screenx.models import Project
from screenx.utils import ImportFiles
from screenx.file_utils import join_path, sanitize_filename

from .utils_db import save_file
from .models import Collection
from .export import NotebookExport, ELNFormatExport
from .imports import NotebookImport
from .api.serializers import RecordFileSerializer

User = get_user_model()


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

            status = True
            data = {"messages": ["test"]}
            # time.sleep(5)
            # with transaction.atomic():
            #     _, ress = imp.run(i.type_dir(imp.name), **import_args)

            # status, fn, data = ress[0]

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
