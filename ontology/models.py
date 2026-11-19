from django.db import models

from django.contrib.postgres.fields import ArrayField


class Searchindex(models.Model):

    class Stypes(models.TextChoices):
        SYN = "SYN", "Synonym"
        LBL = "LBL", "Label"
        AID = "AID", "Alternative ID"

    value = models.CharField(max_length=255, db_index=True)

    stype = models.CharField(max_length=3, choices=Stypes.choices)

    oclass = models.ForeignKey('Oclass', on_delete=models.CASCADE, null=True)


class Oclass(models.Model):

    iri = models.CharField(max_length=255, db_index=True)

    cid = models.CharField(max_length=255, db_index=True, null=True)

    ontology = models.CharField(max_length=64, db_index=True)

    subsets = ArrayField(
        models.CharField(max_length=32, blank=True),
        null=True,
        db_index=True
    )


class OntologyCache(models.Model):

    id = models.CharField(max_length=32, primary_key=True)

    name = models.CharField(max_length=255)

    description = models.TextField()

    service = models.CharField(max_length=64)


class TermCacheManager(models.Manager):

    def update_cache(self, res, ontology, query=None, subset=None):
        try:
            t = self.get(iri=res["iri"])
            t.ontologies = [*(set(t.ontologies) | {ontology})]
            t.synonyms = [*(set(t.synonyms) | set(res.get("synonym") or []))]
            t.ontologies = [*(set(t.ontologies) | ({subset} if subset else set()))]
            if query:
                t.query = [*(set(t.query) | {query})]
            t.save()
        except TermCache.DoesNotExist:
            desc = res.get("description") or "",
            while isinstance(desc, (list, tuple)) and len(desc) > 0:
                desc = desc[0]
            # if isinstance(desc, list):
            #     desc = desc[0]
            self.create(
                iri=res["iri"],
                label=res["label"],
                short_form=res.get("short_form") or "",
                description=desc,
                ontologies=[ontology],
                synonyms=res.get("synonym") or [],
                subsets=[subset] if subset else [],
                query=[query] if query else []
            )


class TermCache(models.Model):

    objects = TermCacheManager()

    iri = models.CharField(max_length=512, primary_key=True)
    short_form = models.CharField(max_length=128)
    label = models.CharField(max_length=512)
    description = models.TextField()
    ontologies = ArrayField(
        models.CharField(max_length=32, blank=True),
        null=False,
        db_index=True,
    )
    synonyms = ArrayField(
        models.CharField(max_length=128, blank=True),
        null=True,
        db_index=True,
    )
    subsets = ArrayField(
        models.CharField(max_length=128, blank=True),
        null=True,
        db_index=True,
    )
    query = ArrayField(
        models.CharField(max_length=128, blank=True),
        null=True,
        db_index=True,
    )
    updated = models.DateTimeField(auto_now=True)
