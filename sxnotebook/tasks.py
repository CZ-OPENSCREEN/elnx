import os

from django.conf import settings

from screenx.celery import app

from .export import NotebookExport


def export_name(ids):
    return f"notebook_export_{'-'.join([str(i) for i in ids])}.zip"


@app.task(bind=True)
def archive_notebooks(self, ids, url_template, notebook_project_url):
    ne = NotebookExport(ids, notebook_project_url)
    res = ne.run()
    res.seek(0)
    rd = os.path.join(settings.CELERY_TMP, "task-download", self.request.id)
    os.makedirs(rd, exist_ok=True)
    name = export_name(ids)
    fp = os.path.join(rd, name)
    with open(fp, "wb") as w:
        w.write(res.read())

    return {
        "url": url_template.replace("__task_id__", self.request.id).replace("__name__", name)
    }
