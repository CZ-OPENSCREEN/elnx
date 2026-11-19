from django.db import models
from django.contrib.postgres.fields import ArrayField

from .utils import get_ontology


class ParameterTypeBase(models.Model):

    class Meta:
        abstract = True

    class Statuses(models.TextChoices):
        REQUIRED = 'RQ', 'Required'
        RECOMMENDED = 'RD', 'Recommended'
        FREE = 'FR', 'Free'

    name = models.SlugField(max_length=255, null=True, blank=True)

    label = models.CharField(max_length=255, blank=False)

    status = models.CharField(
        max_length=2,
        choices=Statuses.choices,
        default=Statuses.REQUIRED,
    )

    many = models.BooleanField(default=False)

    ontology = ArrayField(
        models.CharField(
            max_length=64,
            # choices=ontology_choices()
        )
    )

    subset = models.CharField(
        max_length=64, null=True, blank=True,
        # choices=subset_choices(),
        help_text="One of predefined subset of the ontology"
    )

    children_of = ArrayField(
        models.CharField(max_length=256),
        null=True, blank=True
    )

    group = models.CharField(
        max_length=255,
        default="",
        blank=True
    )

    service = models.CharField(
        default=None, null=True, blank=True,
    )

    def __str__(self):
        return self.name or ""


class ParameterBase(models.Model):

    class Meta:
        abstract = True

    name = models.CharField(
        max_length=128,
        default="",
    )

    ontology = models.CharField(
        max_length=128,
        null=True,
        blank=True
    )

    iri = models.CharField(
        max_length=255,
        null=True,
        blank=True
    )

    short_form = models.CharField(
        max_length=64,
        blank=True,
        null=True,
    )

    label = models.CharField(
        max_length=255,
        default="",
    )

    group = models.CharField(
        max_length=255,
        default="",
        blank=True
    )

    def as_json(self):
        res = {}
        for n in ["id", "name", "ontology", "iri", "label"]:
            res[n] = getattr(self, n)
        if self.ontology and self.iri:
            get_accession = get_ontology(self.ontology)["accession"]
            ontology = get_ontology(self.ontology)["ontology"]
            term = ontology[self.iri]
            accession = None
            try:
                accession = term.id.first()
            except AttributeError:
                accession = get_accession(self.iri)
            res["accession"] = accession

        return res
