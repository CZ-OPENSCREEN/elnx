import json
import logging

from screenx import protected_http_client as client

from .utils_service_base import PROXIES, OntologyService

logger = logging.getLogger(__name__)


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

    def search(self, ontologies, q, children_of=None, idx=0, exact=False):
        BASE_URL = "https://api.cellosaurus.org/search/cell-line"
        res = []
        rows = 1000 if exact else 20
        params = {"q": q, "rows": rows, "fields": "idsy,acas,sx,ca,ag,ox,sy", "start": idx * rows}

        try:
            resp = client.get(
                BASE_URL,
                params=params,
                headers={"Accept": "application/json"},
                proxies=PROXIES
            )
            data = json.loads(resp)
            for d in data["Cellosaurus"]["cell-line-list"]:
                clid = None
                clids = set()
                for al in d["accession-list"]:
                    if al["type"] == "primary" and clid is None:
                        clid = al["value"]
                    clids.add(al["value"].lower())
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
                if exact:
                    ql = q.lower()
                    if ql not in clids and ql != name.lower() and ql not in {s.lower() for s in synonym}:
                        continue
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
        except Exception:
            logger.exception("Failed to get Cellosaurus request - params: %s", json.dumps(params))

        return {"results": res}
