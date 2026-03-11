from django.contrib.contenttypes.fields import GenericRelation
from django.db import models


class MetadataModel(models.Model):

    class Meta:
        abstract = True

    metadata = models.JSONField(
        default=dict,
        blank=True
    )

    # metadata_objects = GenericRelation(
    #     "sxmetadata.Metadata",
    #     content_type_field="objecttype",
    #     object_id_field="object_id",
    # )
