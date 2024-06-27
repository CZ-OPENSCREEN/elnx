import json
import os
import re
from urllib import parse

import requests

BASE_URL = "http://www.ebi.ac.uk/ols4/api/"
PROXIES = {}

try:
    from django.conf import settings

    if getattr(settings, "HTTP_PROXY"):
        PROXIES["http"] = getattr(settings, "HTTP_PROXY")

    if getattr(settings, "HTTPS_PROXY"):
        PROXIES["https"] = getattr(settings, "HTTPS_PROXY")

except Exception as e:
    print(e)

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


def search_term(ontology, q, children_of=None):
    url = os.path.join(BASE_URL, "select")
    # url = os.path.join("https://www.ebi.ac.uk/ols4/api/v2", "entities")
    # params = {
    #     "ontologyId": ontology,
    #     "search": q, "exactMatch": "false", "lang": "en", "includeObsoleteEntities": "false"
    # }
    params = {
        "ontology": ontology, "type": "class", "queryFields": "label,synonym", "rows": 20,
        "q": q, "exact": "false"
    }
    if children_of:
        params["childrenOf"] = children_of
        # ",".join([
        #     parse.quote_plus(ch) for ch in children_of
        # ])

    resp = requests.get(url, params=params, headers={"Accept": "application/json"}, 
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


def search_ontology(q):
    url = os.path.join(
        BASE_URL, "v2", "ontologies"
    )

    params = {
        # "search": f"*{q}*",
        "size": 20,
        "lang": "en",
        "exactMatch": "false",
        "includeObsoleteEntities": "false",
    }

    resp = requests.get(
        url,
        params={**params, **{"exactMatch": "true", "search": q}},
        headers={"Accept": "application/json"},
        proxies=PROXIES
    )

    elms = []
    if resp.status_code == 200:
        elms = json.loads(resp.text)["elements"]

    if not elms:
        q = q.strip()
        q = re.sub(r"\s+", " ", q)
        q = q.replace(" ", "*")
        params["search"] = f"*{q}*"

        resp = requests.get(
            url, params=params, headers={"Accept": "application/json"},
            proxies=PROXIES
        )
        if resp.status_code == 200:
            elms = json.loads(resp.text)["elements"]
    res = []
    for ont in elms:
        res.append({
            "label": ont["title"],
            "value": ont["ontologyId"],
            "description": ont.get("description", ""),
        })
    return res
