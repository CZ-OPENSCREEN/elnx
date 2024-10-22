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
