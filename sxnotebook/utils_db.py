import os
import re

from django.http import Http404
from django.db.models import Q

from . import models


def get_project_collection(kwargs):
    try:
        proj = models.Project.objects.get(pk=kwargs["project"])
        collection = None
        if "collection" in kwargs:
            collection = models.Collection.objects.get(
                pk=kwargs["collection"], project=proj
            )
        elif "collection-slug" in kwargs:
            collection = models.Collection.objects.get(
                slug=kwargs["collection-slug"], project=proj
            )
        return proj, collection
    except (models.Project.DoesNotExist, models.Collection.DoesNotExist):
        raise Http404


def is_project_supervisor(user, project):
    return models.ProjectRole.objects.filter(
        project=project, role=models.ProjectRole.Roles.supervisor, user=user
    ).count() > 0


def clean_files(ids):
    """Check files from list, if they have no reference, delete them"""
    to_del = set()
    rv2f = models.RecordVersion.files.through
    for d in ids:
        if rv2f.objects.filter(recordfile__pk=d).count() == 0:
            to_del.add(d)
    if to_del:
        # print(f"DELETED {to_del}")
        del_objs = models.RecordFile.objects.filter(pk__in=to_del)
        del_paths = [(do.pk, do.file.path) for do in del_objs]
        del_objs.delete()
        for pk, dp in del_paths:
            pth, fn = os.path.split(dp)
            for f in os.listdir(pth):
                if f.startswith(pk):
                    os.remove(os.path.join(pth, f))


def process_search_text(text, qs, chunk_range=20, chunk_join_limit=3):
    print(qs)
    text_lower = text.lower()
    tl = len(text_lower)
    from_start = to_end = False
    chunks = []
    for q in qs:
        q = q.lower()
        start = 0
        while True:
            try:
                ms = text_lower.index(q, start)
                chstart = max(ms - chunk_range, 0)
                if chstart == 0:
                    from_start = True

                chend = min(ms + len(q) + chunk_range, tl)
                if chend == tl:
                    to_end = True
                chunks.append((chstart, chend))
                start = ms + len(q)
            except ValueError:
                break
    chunks.sort(key=lambda ch: ch[0])
    print(chunks)
    jchunks = []
    while chunks:
        start, end = chunks.pop(0)
        while True:
            if chunks:
                nstart, nend = chunks[0]
                if nstart - chunk_join_limit <= end:
                    nch = chunks.pop(0)
                    end = max(nch[1], end)
                else:
                    break
            else:
                break
        jchunks.append((start, end))
    res = []
    for i, (start, end) in enumerate(jchunks):
        se = ee = "..."
        if i == 0 and from_start:
            se = ""
        if i == len(jchunks) - 1 and to_end:
            ee = ""
        res.append(f"{se}{text[start:end]}{ee}")
    print(res)
    return res


def search(project, query, collection=None):
    res = {}

    qobjs = []
    qps = re.split(r"\s+", query)
    for qp in qps:
        qobjs.append(Q(plaintext__icontains=qp))
    for pk, rec, text, latest, lbl, cr, rcr in models.RecordVersion.objects.filter(
        *qobjs, concept=False
    ).order_by("-created").values_list(
        "pk", "record_id", "plaintext", "latest", "label", "created",
        "record__created",
    ):
        if rec not in res:
            res[rec] = {
                "label": lbl,
                "pk": pk,
                "matches": process_search_text(text, qps),
                "latest": latest,
                "created": cr.isoformat(),
                "record_created": rcr.isoformat(),
                "query": qps,
            }

    res_list = list(res.values())
    res_list.sort(key=lambda x: x["record_created"], reverse=True)

    return res_list
