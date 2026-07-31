from screenx.utils import ArrayToString
import os

from diff_match_patch import diff_match_patch

from django.db import models
# from django.db.models import Q
from django.contrib.postgres.fields import ArrayField
from django.contrib.postgres.search import SearchVectorField
from django.contrib.postgres.indexes import GinIndex
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.utils import timezone
from django.utils.functional import cached_property

# from ModelTracker.Tracker import ModelTracker
# from django_utils.middleware import get_current_user
from mptt.models import MPTTModel, TreeForeignKey
from screenx.html_sanitization import SANITIZER
from screenx.models import ScreenxModel  # , Project, ProjectRole
from screenx.file_utils import join_path
from screenx import utils_fulltext
from sxmetadata.base import MetadataModel

from .constants import ZENODO_UPLOAD_TYPES, ZENODO_ACCESS_RIGHTS


User = get_user_model()


class Collection(ScreenxModel, MPTTModel):
    class MPTTMeta:
        order_insertion_by = ["id"]

    name = models.CharField(max_length=255)
    slug = models.SlugField()
    project = models.ForeignKey("screenx.Project", on_delete=models.PROTECT)
    project_id: int
    parent = TreeForeignKey('self', null=True, related_name='children', on_delete=models.CASCADE)
    created = models.DateTimeField(auto_now_add=True, null=True)
    custom_sort = ArrayField(models.IntegerField(), blank=True, null=True, default=None)

    @property
    def url(self):
        return reverse(
            f"notebook:collection{'-slug' if self.slug else ''}",
            args=[self.project_id, self.slug or self.pk]
        )

    def prepend_custom_sort(self, record_id: int):
        if self.custom_sort and self.custom_sort[0] != record_id:
            if record_id in self.custom_sort:
                self.custom_sort.remove(record_id)
            self.custom_sort.insert(0, record_id)
            self.save()
        if self.parent:
            self.parent.prepend_custom_sort(record_id)

    def __str__(self):
        return f"Collection: {self.name}"


# class RecordManager(models.Manager):
#     def get_queryset(self):
#         user = get_current_user()
#         qs = super().get_queryset()
#         if user and not user.is_superuser and not user.is_anonymous:
#             groups = user.user_groups.all()
#             # roles = ProjectRole.Roles
#             # projs = Project.objects.filter(
#             #     projectrole__user=user,
#             #     projectrole__role__in=[roles.supervisor, roles.researcher]
#             # ).values_list("pk", flat=True)
#             projs = Project.objects.all().values_list("pk", flat=True)
#             qs = qs.filter(
#                 Q(project_id__in=projs)
#                 | (
#                     Q(project__isnul=True)
#                     & (
#                         Q(user_groups__in=groups)
#                         | Q(user_groups__isnull=True)
#                     )
#                 )
#             )
#         return qs


class Record(ScreenxModel):

    # objects = RecordManager()

    # null project and collection = template
    project = models.ForeignKey(
        "screenx.Project", on_delete=models.PROTECT, null=True, blank=True,
        help_text="Project containing the record. Can only be null for concepts."
    )
    project_id: int | None
    collection = models.ForeignKey(
        Collection, on_delete=models.PROTECT, null=True, blank=True,
        help_text="Collection containing the record. Can only be null for concepts."
    )
    collection_id: int | None
    user = models.ForeignKey(User, on_delete=models.PROTECT, help_text="Author of the record first version.")
    user_id: int
    created = models.DateTimeField(auto_now_add=True, help_text="When was the record created.")
    versions = models.IntegerField(
        default=1,
        help_text="Number of published RecordVersions referencing this record. Concepts are not counted."
    )
    concept = models.BooleanField(
        default=False, help_text="Whether this record is a concept and visible only to the author."
    )
    deleted = models.DateTimeField(
        null=True, blank=True, help_text="When was this record hidden, or null if still visible."
    )
    imported = models.DateTimeField(
        null=True, blank=True, help_text="When was this record imported, or null if not imported."
    )
    locked = models.DateTimeField(
        null=True, blank=True, help_text="When was this record locked for editing, or null if not locked."
    )

    recordversion_set: models.Manager['RecordVersion']


def content_file_path(instance, filename):
    now = timezone.now()
    return join_path(
        'notebook', now.strftime("%Y"), now.strftime("%m"), now.strftime("%d"), instance.pk
    )


class RecordFile(ScreenxModel):

    # content = models.ForeignKey(Content, on_delete=models.PROTECT)
    id = models.CharField(max_length=40, primary_key=True)  # type: ignore[bad-override]
    file = models.FileField(upload_to=content_file_path)
    name = models.CharField(max_length=255)
    type = models.CharField(max_length=128)
    created = models.DateTimeField(auto_now_add=True)
    md5hash = models.CharField(max_length=32)

    tags = None

    @cached_property
    def url(self, project=None, record=None):
        return reverse("notebook:get-file", args=[self.id])

    @cached_property
    def is_image(self):
        return self.type.split("/")[0] == "image"

    @cached_property
    def url_thumbnail_none(self):
        if self.is_image:
            if os.path.exists(f"{self.file.path}_tn_none"):
                return True
            return False
        return True

    @cached_property
    def url_thumbnail_small(self):
        if self.is_image:
            if os.path.exists(f"{self.file.path}_tn_small"):
                return reverse("notebook:get-thumbnail", args=[self.id, "small"])
            else:
                return self.url
        else:
            return None

    @cached_property
    def url_thumbnail_large(self):
        if self.is_image:
            if os.path.exists(f"{self.file.path}_tn_large"):
                return reverse("notebook:get-thumbnail", args=[self.id, "large"])
            else:
                return self.url_thumbnail_full
        else:
            return None

    @cached_property
    def url_thumbnail_full(self):
        if self.is_image:
            if os.path.exists(f"{self.file.path}_tn_full"):
                return reverse("notebook:get-thumbnail", args=[self.id, "full"])
            else:
                return self.url
        else:
            return None

    @cached_property
    def json_data(self):
        if os.path.exists(f"{self.file.path}_json"):
            return reverse("notebook:get-json-data", args=[self.id])
        else:
            return None


class RecordVersion(ScreenxModel, MetadataModel):

    class Meta(ScreenxModel.Meta):
        constraints = [
            models.UniqueConstraint(
                name="single_latest_version",
                fields=("record", "latest"),
                condition=models.Q(latest=True),
                violation_error_message="Record version duplication prevented",
                # deferrable=models.deferrable.DEFERRED
            ),
            models.UniqueConstraint(
                name="single_record_concept",
                fields=("record", "concept", "user"),
                condition=models.Q(concept=True),
                violation_error_message="Multiple record concept violation prevented"
                # deferrable=models.deferrable.DEFERRED
            ),
        ]

        indexes = (
            GinIndex('tsvector',
                     name="sxnotebook_rv_tsvector",
                     condition=models.Q(concept=False, latest=True)),
        )

    record = models.ForeignKey(Record, on_delete=models.PROTECT)
    record_id: int
    label = models.CharField(max_length=255)
    text = models.TextField(default="", blank=True, help_text="HTML text of the record.")
    plaintext = models.TextField(
        default="", blank=True, help_text="Plain text of the record with formatting removed."
    )
    user = models.ForeignKey(User, on_delete=models.PROTECT, help_text="Author of the record version.")
    created = models.DateTimeField(auto_now_add=True)
    modified = models.DateTimeField(null=True)
    latest = models.BooleanField(default=True, help_text="True if this is the latest version of the record.")
    files = models.ManyToManyField(RecordFile, help_text="List of attachments.")
    concept = models.BooleanField(default=False)
    signed_time = models.DateTimeField(default=None, null=True, blank=True)
    signed_by = models.ForeignKey(
        User, default=None, null=True,
        on_delete=models.PROTECT, related_name="signed_records"
    )

    # just for templates
    user_groups = models.ManyToManyField(
        "screenx.UserGroup", blank=True,
        help_text=(
            "Which user groups have access to this record template. "
            "Has no meaning outside of record templates."
        )
    )
    public = models.BooleanField(
        default=False, blank=False,
        help_text="Whether the record template is public. Has no meaning outside of record templates."
    )
    lock = models.CharField(max_length=512, default=None, null=True)

    # denormalized tag names for fulltext search
    # we can't index multiple tables at once
    tag_names = ArrayField(models.TextField(), default=list)
    tsvector = models.GeneratedField(
        # TODO: metadata values
        expression=utils_fulltext.create_vector(
                ("plaintext", 'B'),
                ("label", 'A'),
                (ArrayToString('tag_names', ' ', function='array_to_string_immutable'), 'B')),
        output_field=SearchVectorField(),
        db_persist=True,
        null=False
    )

    def save(self, *args, disable_all_processing=False, **kwargs):
        # for extremely rare cases
        if disable_all_processing:
            super().save(*args, **kwargs)
            return
        self.text = SANITIZER.clean(self.text)
        if self.concept:
            self.latest = False
        elif not self.pk:
            from .utils import html_text
            self.plaintext = f"{self.label} {html_text(self.text)}"
        pv = None
        if self.latest:
            try:
                pv = RecordVersion.objects.get(
                    record=self.record, latest=True
                )
                pv.latest = False
                dmp = diff_match_patch()
                pv.text = dmp.patch_toText(dmp.patch_make(self.text, pv.text))
                pv.save(disable_all_processing=True)
            except self.DoesNotExist:
                pass
        super().save(*args, **kwargs)
        if not self.concept:
            self.record.versions = self.record.recordversion_set.filter(concept=False).count()
            self.record.save()
        self.tags.set(self.tag_names)


class Comment(ScreenxModel):

    user = models.ForeignKey(User, on_delete=models.PROTECT)
    record = models.ForeignKey(Record, on_delete=models.PROTECT)
    version = models.ForeignKey(RecordVersion, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    modified = models.DateTimeField(auto_now=True)
    text = models.TextField()
    parent = models.ForeignKey("self", on_delete=models.CASCADE, null=True)


# class MetadataTemplate(Timestamps):
#     name = models.CharField(max_length=128)
#     public = models.BooleanField(default=False)
#     data = models.JSONField(default=list)
#     user = models.ForeignKey(User, on_delete=models.PROTECT)
#     user_groups = models.ManyToManyField("screenx.UserGroup", blank=True)


class ZenodoUpload(ScreenxModel):
    version = models.ForeignKey(RecordVersion, on_delete=models.PROTECT)
    user = models.ForeignKey(User, on_delete=models.PROTECT)
    creators = models.JSONField(default=list, blank=True)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    upload_type = models.CharField(max_length=20, choices=ZENODO_UPLOAD_TYPES, default="dataset")
    access_right = models.CharField(max_length=20, choices=ZENODO_ACCESS_RIGHTS, default="open")
    extra_metadata = models.JSONField(default=dict, blank=True)
    url = models.URLField(blank=True, null=True)
    created = models.DateTimeField(auto_now_add=True)
    draft = models.BooleanField(default=False)
