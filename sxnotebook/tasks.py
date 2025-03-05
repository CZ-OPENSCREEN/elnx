import os
import shutil
# import time
import tempfile

# from django.conf import settings
from django.contrib.auth import get_user_model
# from django.db import transaction

from screenx.celery import app
from screenx.models import Project
from screenx.utils import ImportFiles

from .models import Collection
from .export import NotebookExport
from .imports import NotebookImport

User = get_user_model()


def export_name(ids):
    return f"notebook_export_{'-'.join([str(i) for i in ids])}.zip"


# def archive_notebooks(self, ids, url_template, notebook_project_url):
@app.task(bind=True)
def archive_notebooks(self, ids, notebook_project_url):
    ne = NotebookExport(ids, notebook_project_url)
    res = ne.run()
    res.seek(0)
    rd = os.path.join(tempfile.gettempdir(), "task-download", self.request.id)
    os.makedirs(rd, exist_ok=True)
    name = export_name(ids)
    fp = os.path.join(rd, name)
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
        status, msgs = imp.file_check(os.path.join(d, fn))
        if not status:
            return {
                "status": False, "messages": msgs
            }
        else:
            i.upload_dir(
                os.path.join(d, fn),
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
