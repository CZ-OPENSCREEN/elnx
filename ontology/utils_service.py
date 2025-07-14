# import re
from collections import defaultdict
# import os

# from django.db.models import Q

from .models import OntologyCache
from .utils_ols import OLS
from .utils_cellosaurus import Cellosaurus
from .utils_kegg import KEGG
from .utils_reactome import Reactome


services = [OLS(), Cellosaurus(), KEGG(), Reactome()]


def cache_ols():
    OntologyCache.objects.all().delete()
    res = []
    for svc in services:
        for ont in svc.get_ontologies():
            res.append(OntologyCache(**ont, service=svc.name))
    if res:
        OntologyCache.objects.bulk_create(res)


def search_terms(ontology, q, children_of=None, idx=0):
    try:
        idx = int(idx)
    except Exception:
        idx = 0
    onts = ontology.split(",")
    svc2onts = defaultdict(list)
    for ont, svc in OntologyCache.objects.filter(
        pk__in=onts
    ).values_list("pk", "service"):
        svc2onts[svc].append(ont)

    res = []
    for service in services:
        if service.name in svc2onts:
            res.extend(service.search(onts, q, children_of, idx)["results"])
    return {"results": res}
