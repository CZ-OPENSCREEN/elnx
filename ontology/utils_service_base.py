import abc

from django.conf import settings


class OntologyService(abc.ABC):

    @abc.abstractmethod
    def name(self):
        pass

    @abc.abstractmethod
    def get_ontologies(self):
        return [{
            "id": "ontology ID",
            "name": "Ontology name",
            "description": "[optional] ontology description"
        }, {}]

    @abc.abstractmethod
    def search(self, ontologies, q, children_of=None, idx=0, exact=False):
        pass


PROXIES = {}

hp = getattr(settings, "HTTP_PROXY", None)
hps = getattr(settings, "HTTPS_PROXY", None)
if hp:
    PROXIES["http"] = hp

if hps:
    PROXIES["https"] = hps
