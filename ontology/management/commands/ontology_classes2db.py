from django.core.management.base import BaseCommand
from django.db import transaction

from ontology.utils import get_ontologies, get_ontology, get_descendants
from ontology import models


class Command(BaseCommand):

    help = "Create cache for ontologies"

    def add_arguments(self, parser):

        parser.add_argument("ontologies", nargs="*")

    def handle(self, *args, **options):
        self.oclasses = []
        self.sis = []
        self.iris = set()
        if options["ontologies"]:
            ontologies = [get_ontology(x) for x in options["ontologies"]]
        else:
            ontologies = get_ontologies()

        Stypes = models.Searchindex.Stypes
        for o in ontologies:
            print(o["name"])
            self.current_ontology = o["name"]
            models.Oclass.objects.filter(ontology=o["name"]).delete()
            ont = o["ontology"]
            subsets = {}
            for sn, sroot in o["subsets"].items():
                subsets[sn] = {c.iri for c in get_descendants(ont[sroot])}
            self.cc = 0
            iriset = set()
            syn_attrs = ["hasExactSynonym", "IAO_0000118"]
            syn_attrs.extend(o.get("synonyms", []))
            for c in ont.classes():
                iri = c.iri
                if iri in iriset:
                    continue
                iriset.add(iri)
                self.cc += 1
                if self.cc % 10000 == 0:
                    print("{} classes".format(self.cc))
                    self.dump()
                label = c.label.first()
                syns = []
                for sa in syn_attrs:
                    for s in getattr(c, sa, []):
                        syns.append(s)
                cid = None
                try:
                    cid = c.id.first()
                except AttributeError:
                    pass

                if not cid:
                    cid = o["accession"](iri)  # pyrefly: ignore[not-callable]

                ssts = []
                for ssn, ssnodes in subsets.items():
                    if iri in ssnodes:
                        ssts.append(ssn)

                self.iris.add(iri)

                oclass = models.Oclass(
                    iri=iri,
                    cid=cid,
                    ontology=o["name"],
                    subsets=ssts if ssts else None,
                )

                self.oclasses.append(oclass)

                if label:
                    self.sis.append(models.Searchindex(
                        oclass=oclass,
                        value=label,
                        stype=Stypes.LBL,
                    ))

                for s in syns:
                    if len(s) <= 255:
                        self.sis.append(models.Searchindex(
                            oclass=oclass,
                            value=s,
                            stype=Stypes.SYN,
                        ))
                for aid in getattr(c, "hasAlternativeId", []):
                    self.sis.append(models.Searchindex(
                        oclass=oclass,
                        value=aid,
                        stype=Stypes.AID
                    ))
            self.dump()

    def dump(self):
        if self.oclasses:
            with transaction.atomic():
                models.Oclass.objects.bulk_create(self.oclasses)
                iri2oc = {
                    c.iri: c for c in models.Oclass.objects.filter(
                        iri__in=self.iris,
                        ontology=self.current_ontology
                    )
                }

                for si in self.sis:
                    si.oclass = iri2oc[si.oclass.iri]
                models.Searchindex.objects.bulk_create(self.sis)
                self.sis = []
                self.oclasses = []
                self.iris = set()
