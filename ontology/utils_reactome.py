import json
import logging

from screenx import protected_http_client as client

from .utils_service_base import PROXIES, OntologyService

logger = logging.getLogger(__name__)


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

    def search(self, ontologies, q, children_of=None, idx=0, exact=False):
        res = []
        count = 0
        params = {
            "query": q,
            "species": "Homo sapiens",
            "types": "Pathway",
            "rows": 20,
            "Start row": idx * 20,  # yes, really
            "cluster": "true",
            "parserType": "STD",
        }
        try:
            resp = client.get(
                BASE_URL,
                headers={
                    "Accept": "application/json",
                    "User-Agent": (  # pacifier for Cloudflare
                        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                        "(KHTML, like Gecko) Chrome/154.0.0.0 Safari/537.36"
                    )
                },
                params=params,
                proxies=PROXIES
            )

            results = json.loads(resp)["results"][0]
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
        except Exception:
            logger.exception("Unable to get query from Reactome: %s", json.dumps(params))
        return {"results": res, "count": count}
