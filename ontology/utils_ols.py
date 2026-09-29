import json
import os
# import re
from urllib import parse

import requests

from .utils_service_base import OntologyService, PROXIES


BASE_URL = "http://www.ebi.ac.uk/ols4/api/"


def get_params(page=0, size=20):
    return {
        "includeObsoletes": "false",
        "lang": "en",
        "page": page,
        "size": size,
        "sort": "string",
        "forceFirstAndLastRels": "true",
    }


def get_root(ontology):
    url = os.path.join(BASE_URL, "ontologies", ontology, "terms", "roots")
    req = requests.get(url, params=get_params(), proxies=PROXIES)
    resp = json.loads(req.text)
    terms = resp["_embedded"]["terms"]
    res = []
    for t in terms:
        res.append({
            "name": t["label"],
            "children": t["has_children"],
            "opened": False,
            "checked": False,
            "selected": False,
            "node_id": t["iri"],
        })
    # print(res)
    return res


def search_term(ontology, q, children_of=None, idx=0):
    url = os.path.join(BASE_URL, "select")
    # url = os.path.join("https://www.ebi.ac.uk/ols4/api/v2", "entities")
    # params = {
    #     "ontologyId": ontology,
    #     "search": q, "exactMatch": "false", "lang": "en", "includeObsoleteEntities": "false"
    # }
    params = {
        "ontology": ontology, "type": "class", "queryFields": "iri,label,synonym,short_form", "rows": 20,
        "q": q, "exact": "false", "start": idx * 20,
        "fieldList": (
            "iri,ontology_name,ontology_prefix,"
            "short_form,description,id,label,obo_id,synonym"
        )
    }
    if children_of:
        params["childrenOf"] = children_of
        # ",".join([
        #     parse.quote_plus(ch) for ch in children_of
        # ])

    resp = requests.get(
        url, params=params, headers={"Accept": "application/json"},
        proxies=PROXIES
    )
    if resp.status_code == 200:
        res = json.loads(resp.text)

        return {
            "results": res["response"]["docs"],
            "count": res["response"]["numFound"],
            "q": res["responseHeader"]["params"]["q"]
        }


def get_term(ontology, iri=None):
    url = os.path.join(
        BASE_URL, "ontologies", ontology, "terms",
        parse.quote(parse.quote_plus(
            "http://www.bioassayontology.org/bao#BAO_0140011"
        ))  # WTF?
    )
    resp = requests.get(
        url, headers={"Accept": "application/json"}, proxies=PROXIES
    )
    res = None
    if resp.status_code == 200:
        res = json.loads(resp.text)
    return res
    # if node_id is None:
    #     return get_root()
    # else:

    #     node = ontology[node_id]
    #     children = []
    #     for c in get_children(node):
    #         children.append(c)
    # res = []
    # for child in children:
    #     has_children = node_has_children(child)
    #     res.append(serialize_node(child, has_children))
    # res.sort(key=lambda x: x["name"])

    # return {
    #     "children": res,
    # }


def get_ontology(name):
    url = os.path.join(
        BASE_URL, "ontologies", name,
    )

    resp = requests.get(
        url, headers={"Accept": "application/json"},
        proxies=PROXIES
    )
    res = None
    if resp.status_code == 200:
        res = json.loads(resp.text)
    return res


class OLS(OntologyService):

    name = "ols"

    def get_ontologies(self):
        res = []
        url = os.path.join(
            BASE_URL, "ontologies"
        )

        params = {
            "size": 50,
            "lang": "en",
            "exactMatch": "false",
            "includeObsoleteEntities": "false",
        }

        def get_page(page=0):
            resp = requests.get(
                url,
                params={**params, "page": page},
                headers={"Accept": "application/json"},
                proxies=PROXIES
            )
            if resp.status_code == 200:
                return json.loads(resp.text)
            raise Exception("Bad response")

        def process_page(page):
            # buff = []
            for ont in page["_embedded"]["ontologies"]:
                res.append({
                    "id": ont["ontologyId"],
                    "name": ont["config"]["title"] or ont["ontologyId"],
                    "description": ont["config"].get("description") or "",
                })
                # OLSCache(
                #     id=ont["ontologyId"],
                #     name=ont["config"]["title"] or ont["ontologyId"],
                #     description=ont["config"].get("description") or "",
                # )
            # if buff:
            #     OLSCache.objects.bulk_create(buff)
        fp = get_page()
        process_page(fp)
        for i in range(1, fp["page"]["totalPages"]):
            process_page(get_page(i))
        return res

    def search(self, ontologies, q, children_of=None, idx=0):
        return search_term(",".join(ontologies), q, children_of, idx)


# def search_ontology(q):
#     url = os.path.join(
#         BASE_URL, "v2", "ontologies"
#     )

#     params = {
#         # "search": f"*{q}*",
#         "size": 20,
#         "lang": "en",
#         "exactMatch": "false",
#         "includeObsoleteEntities": "false",
#     }

#     resp = requests.get(
#         url,
#         params={**params, **{"exactMatch": "true", "search": q}},
#         headers={"Accept": "application/json"},
#         proxies=PROXIES
#     )

#     elms = []
#     if resp.status_code == 200:
#         elms = json.loads(resp.text)["elements"]

#     if not elms:
#         q = q.strip()
#         q = re.sub(r"\s+", " ", q)
#         q = q.replace(" ", "*")
#         params["search"] = f"*{q}*"

#         resp = requests.get(
#             url, params=params, headers={"Accept": "application/json"},
#             proxies=PROXIES
#         )
#         if resp.status_code == 200:
#             elms = json.loads(resp.text)["elements"]
#     res = []
#     for ont in elms:
#         res.append({
#             "label": ont["title"],
#             "value": ont["ontologyId"],
#             "description": ont.get("description", ""),
#         })
#     return res
