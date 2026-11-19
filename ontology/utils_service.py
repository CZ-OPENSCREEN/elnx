# import re
from collections import defaultdict

# import os
# from django.db.models import Q
from .models import OntologyCache
from .utils_cellosaurus import Cellosaurus
from .utils_kegg import KEGG
from .utils_ols import OLS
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


def search_terms(ontology, q, children_of=None, idx=0, exact=False):
    if isinstance(children_of, str):
        children_of = [children_of]
    try:
        idx = int(idx)
    except (ValueError, TypeError):
        idx = 0
    onts = ontology.split(",")

    def get_svc2onts(onts):
        res = defaultdict(list)
        for ont, svc in OntologyCache.objects.filter(
            pk__in=onts
        ).values_list("pk", "service"):
            res[svc].append(ont)
        return res

    svc2onts = get_svc2onts(onts)
    if not svc2onts and not OntologyCache.objects.all().count():
        cache_ols()
        svc2onts = get_svc2onts(onts)
    res = []
    for service in services:
        if service.name in svc2onts:
            res.extend(
                (service.search(onts, q, children_of, idx, exact) or {}).get("results") or []
            )
    return {"results": res}
