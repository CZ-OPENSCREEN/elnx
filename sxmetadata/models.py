from django.contrib.contenttypes.fields import GenericRelation
from django.db import models
from django.contrib.auth import models as auth_models
from django.contrib.contenttypes import models as ctt_models
from django.contrib.contenttypes import fields as ctt_fields

from ontology.utils import get_ontology
from ontology.models_base import ParameterTypeBase, ParameterBase
from taggit.managers import TaggableManager

from screenx.models import Timestamps, User, UserGroup


# class MetadataBase(models.Model):
#
#     class Types(models.TextChoices):
#         ontology = "ontology", "Ontology"
#         integer = "integer", "Integer"
#         string = "string", "String"
#         float = "float", "Float"
#         link = "link", "Link"
#         boolean = "boolean", "Boolean"
#         # sxobject = "sxobject", "SXObject"
#
#     class Meta:
#         abstract = True
#
#     key_label = models.CharField(
#         max_length=128,
#         default="",
#     )
#
#     type = models.CharField(
#         max_length=16,
#         choices=Types.choices,
#     )
#
#     source = models.CharField(
#         max_length=128,
#         null=True,
#         blank=True
#     )
#
#     value = models.CharField(
#         max_length=255,
#         null=True,
#         blank=True
#     )
#
#     label = models.CharField(
#         max_length=255,
#         default="",
#     )
#
#     group = models.CharField(
#         max_length=255,
#         default="",
#         blank=True
#     )
#
#     def as_json(self):
#         res = {}
#         for n in ["id", "type", "name", "ontology", "iri", "label", "group"]:
#             res[n] = getattr(self, n)
#         if self.type == MetadataBase.Types.ontology and self.source and self.iri:
#             get_accession = get_ontology(self.source)["accession"]
#             ontology = get_ontology(self.source)["ontology"]
#             term = ontology[self.iri]
#             accession = None
#             try:
#                 accession = term.id.first()
#             except AttributeError:
#                 accession = get_accession(self.iri)
#             res["accession"] = accession
#         return res
#
#
# class Metadata(MetadataBase):
#
#     objecttype = models.ForeignKey(ctt_models.ContentType, on_delete=models.CASCADE,)
#     object_id = models.PositiveIntegerField()
#     object = ctt_fields.GenericForeignKey('objecttype', 'object_id')


class MetadataTemplate(Timestamps):

    tags = TaggableManager(
        help_text="",
        blank=True,
        related_name="template_tags"
    )

    name = models.CharField(
        max_length=128
    )

    public = models.BooleanField(
        default=False
    )

    mandatory = models.BooleanField(
        default=False
    )

    data = models.JSONField(
        default=list
    )

    user = models.ForeignKey(
        User, on_delete=models.PROTECT, related_name="template_user", verbose_name="Created by"
    )
    user_groups = models.ManyToManyField(
        UserGroup, blank=False, related_name="template_user_groups"
    )
    objecttype = models.ForeignKey(
        ctt_models.ContentType, on_delete=models.CASCADE, verbose_name="Object Type"
    )

    def __str__(self):
        return self.name


class LinkableContentType(models.Model):

    objecttype = models.ForeignKey(
        ctt_models.ContentType,
        on_delete=models.CASCADE,
    )

    user_groups = models.ForeignKey(
        UserGroup,
        on_delete=models.CASCADE,
    )


class TemplateableContentType(models.Model):

    objecttype = models.ForeignKey(
        ctt_models.ContentType,
        on_delete=models.CASCADE,
    )

    user_groups = models.ForeignKey(
        UserGroup,
        on_delete=models.CASCADE,
    )
