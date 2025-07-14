import requests
import json
import re

from .utils_service_base import OntologyService, PROXIES


BASE_URL = "https://reactome.org/ContentService/search/query"


class Reactome(OntologyService):

    name = "reactome"

    def get_ontologies(self):
        return [{
            "id": "reactome",
            "name": "Reactome",
            "description": (
                "REACTOME is an open-source, open access, manually "
                "curated and peer-reviewed pathway database. "
                "Our goal is to provide intuitive bioinformatics tools "
                "for the visualization, interpretation and analysis of "
                "pathway knowledge to support basic and clinical research, "
                "genome analysis, modeling, systems biology and education."
            ),
        }]

    def search(self, ontologies, q, children_of=None, idx=0):
        resp = requests.get(
            BASE_URL,
            headers={"Accept": "application/json"},
            params={
                "query": q,
                "species": "Homo sapiens",
                "types": "Pathway",
                "rows": 20,
                "Start row": idx * 20,  # yes, really
                "cluster": "true",
                "parserType": "STD",
            },
            proxies=PROXIES
        )
        res = []
        count = 0
        if resp.status_code == 200:
            results = resp.json()["results"][0]
            count = results["entriesCount"]
            for entry in results["entries"]:
                res.append({
                    "iri": f"https://reactome.org/PathwayBrowser/#/{entry['id']}",
                    "label": entry['name'],
                    "obo_id": entry['id'],
                    "ontology_name": "reactome",
                    "ontology_prefix": "R-HSA",
                    "short_form": entry['id'],
                })
        return {"results": res, "count": count}
