import requests
import json

from .utils_service_base import OntologyService, PROXIES


class Cellosaurus(OntologyService):

    name = "cellosaurus"

    def get_ontologies(self):
        return [{
            "id": "cellosaurus",
            "name": "Cellosaurus - a knowledge resource on cell lines",
            "description": (
                "Cellosaurus is a knowledge resource on cell lines. "
                "It attempts to describe all cell lines used in biomedical research."
            ),
        }]

    def search(self, ontologies, q, children_of=None, idx=0):
        BASE_URL = "https://api.cellosaurus.org/search/cell-line"
        resp = requests.get(
            BASE_URL,
            params={"q": q, "rows": "20", "fields": "idsy,ac,sx,ca,ag,ox,sy", "start": idx * 20},
            headers={"Accept": "application/json"},
            proxies=PROXIES
        )
        res = []
        if resp.status_code == 200:
            data = json.loads(resp.text)
            for d in data["Cellosaurus"]["cell-line-list"]:
                clid = None
                for al in d["accession-list"]:
                    if al["type"] == "primary":
                        clid = al["value"]
                        break
                name = None
                synonym = set()
                for nl in d["name-list"]:
                    if nl["type"] == "identifier":
                        name = nl["value"]
                    elif nl["type"] == "synonym":
                        synonym.add(nl["value"])
                species = map(lambda s: s["label"], d["species-list"])
                vals = {}
                if species:
                    vals["species"] = (", ".join(species))
                for f in ["category", "sex", "age"]:
                    vals[f] = d.get(f) or ""

                label_vals = []
                for f in ["category", "species", "sex", "age"]:
                    if vals[f]:
                        label_vals.append(vals[f])
                r = {
                    "iri": f"https://www.cellosaurus.org/{clid}",
                    "highlightLabel": f"<strong>{name}</strong>: {', '.join(label_vals)}",
                    "label": name,
                    "obo_id": clid,
                    "ontology_name": "cellosaurus",
                    "ontology_prefix": "CVCL",
                    "short_form": clid,
                    "synonym": list(synonym),
                }
                res.append(r)

        return {"results": res}
