import re
import json

from django.http import JsonResponse
from django.db.models import Q
from django.core.exceptions import MultipleObjectsReturned

# from screenx.views import ScreenxView
from screenx.utils import browse_model

from . import utils
from . import models
# from . import utils_ols
from . import utils_service


# class Test(ScreenxView):

#     app = "ontoTest"


def list_ontologies(req):
    res = []
    for ont in utils.get_ontologies(True):
        res.append({
            "name": ont["name"],
            "label": ont["label"],
        })
    return JsonResponse({
        "ontologies": res,
    })


def get_node(req, name):
    return JsonResponse(
        utils.get_node(
            name,
            req.GET.get("node_id"),
            req.GET.get("subset"),
        )
    )


def get_tree(req, name):
    return JsonResponse(
        utils.get_tree(
            name,
            req.GET.get("node_id"),
            req.GET.get("subset"),
        )
    )


def get_term(req, name):
    return JsonResponse(
        utils.serialize_term(
            name,
            req.GET.get("node_id"),
        )
    )


def search_ontology(req, name):
    names = name.split(",")
    # ont = utils.get_ontology(name)
    # ontology = ont["ontology"]
    term = req.GET.get("term", "").strip()
    node_ids = req.GET.getlist("node_ids[]")
    subset = req.GET.get("subset")
    limit = req.GET.get("limit")
    tolerance = req.GET.get("tolerance")

    if limit:
        try:
            limit = int(limit)
        except Exception:
            limit = None

    if tolerance:
        try:
            tolerance = int(tolerance)
        except Exception:
            tolerance = None

    term_split = None
    if node_ids:
        rcs = {
            oc: {"label": None, "synonym": None} for oc in
            models.Oclass.objects.filter(
                Q(cid__in=node_ids) | Q(iri__in=node_ids), ontology__in=names
            )
        }
    else:
        id_hit = None
        try:
            q = Q(ontology__in=names)
            if subset:
                q &= Q(subsets__contains=[subset])
            tq = Q(cid=term) | Q(iri=term)
            idh = models.Oclass.objects.get(tq, q)
            for n in names:
                ont = utils.get_ontology(name)
                ontology = ont["ontology"]
                id_hit = ontology[idh.iri]
                if id_hit:
                    break
        except models.Oclass.DoesNotExist:
            pass
        except MultipleObjectsReturned:
            pass

        if id_hit:
            label = id_hit.label.first()
            return JsonResponse({
                "results": [{
                    "label": label,
                    "name": label,
                    "node_id": id_hit.iri,
                    "iri": id_hit.iri,
                }],
                "overflow": False
            })
        term_split = [x.lower() for x in re.split(r"\s+", term)]

        base_queryset_args = {
            "oclass__ontology__in": names,
        }
        if subset:
            base_queryset_args["oclass__subsets__contains"] = [subset]
        base_query = models.Searchindex.objects.filter(**base_queryset_args)

        for ts in term_split:
            base_query = base_query.filter(value__icontains=ts)

        query = base_query.prefetch_related("oclass")

        rcs = {}
        for r in query:
            rc = r.oclass
            if rc not in rcs:
                rcs[rc] = {
                    "label": None,
                    "synonym": None,
                }

            if r.stype == models.Searchindex.Stypes.LBL:
                rcs[rc]["label"] = r.value

            else:
                if not rcs[rc]["synonym"]:
                    rcs[rc]["synonym"] = r.value

    labels_fill = []
    for rc, r in rcs.items():
        if r["label"] is None:
            labels_fill.append(rc.pk)
    oclass2label = {}
    for r in models.Searchindex.objects.filter(
        oclass_id__in=labels_fill, stype=models.Searchindex.Stypes.LBL
    ):
        oclass2label[r.oclass_id] = r.value

    res = []
    for rc, r in rcs.items():
        label = r["label"]
        label_filled = False
        if label is None:
            label = oclass2label.get(rc.pk)
            r["label"] = label
            label_filled = True

        matched = (r["label"] or r["synonym"]).lower()  # just for sorting
        name = (
            "{} (Synonym: {})".format(label, r["synonym"])
            if label and r["synonym"] and label_filled
            else label or r["synonym"]
        )
        res.append({
            "matched": matched,
            "label": label,
            "name": name,
            "node_id": rc.iri,
            "iri": rc.iri,
        })
    if term_split:
        tl = term_split[0]
        res.sort(
            key=lambda x: (
                (0, len(x["matched"])) if x["matched"].startswith(tl) else (1, 0),
                x["label"]
            )
        )

    overflow = False
    if limit:
        if len(res) > limit + (tolerance if tolerance else 0):
            overflow = len(res) - limit
            res = res[:limit]

    return JsonResponse({
        "results": res,
        "overflow": overflow,
    })


def ols_search(req):

    return JsonResponse(
        utils_service.search_terms(
            req.GET.get("ontology"),
            req.GET.get("q"),
            req.GET.getlist("childrenOf[]"),
            req.GET.get("index"),
        )
        # utils_ols.search_term(
        #     req.GET.get("ontology"),
        #     req.GET.get("q"),
        #     req.GET.getlist("childrenOf[]")
        # )
    )


def ols_ontology(req):
    names = req.GET.get("ontology").split(",")
    res = {}
    for pk, name, svc in models.OntologyCache.objects.filter(
        pk__in=names
    ).values_list("pk", "name", "service"):
        res[pk] = {"title": name, "service": svc}
    return JsonResponse({
        "ontologies": res
    })


def ols_ontology_search(req):
    qs = models.OntologyCache.objects.all()
    if not qs.exists():
        utils_service.cache_ols()
    if "ids" in req.GET:
        ids = json.loads(req.GET["ids"])
        qs = qs.filter(pk__in=ids)

    queryset, count = browse_model(
        qs,
        ["id", "name", "description"],
        req.GET.get("q"),
        req.GET if "page" in req.GET else None

    )
    res = []
    for pk, n, descr, svc in queryset.values_list("pk", "name", "description", "service"):
        res.append({
            "label": n,
            "value": pk,
            "description": descr,
            "service": svc,
        })
    return JsonResponse({
        "results": res or [],
        "count": count,
    })
