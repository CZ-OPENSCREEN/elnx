import os

from django.db import models
from django.contrib.auth import get_user_model
from ModelTracker.Tracker import ModelTracker
from django_utils.middleware import get_current_user

from screenx.models import ScreenxModel, Project, ProjectRole


User = get_user_model()


class Collection(ScreenxModel, ModelTracker):
    name = models.CharField(max_length=255)
    slug = models.SlugField()
    project = models.ForeignKey("screenx.Project", on_delete=models.PROTECT)
    parent = models.ForeignKey("self", on_delete=models.PROTECT, null=True)


class RecordManager(models.Manager):
    def get_queryset(self):
        user = get_current_user()
        qs = super().get_queryset()
        if user and not user.is_superuser and not user.is_anonymous:
            roles = ProjectRole.Roles
            projs = Project.objects.filter(
                projectrole__user=user,
                projectrole__role__in=[roles.supervisor, roles.screener]
            ).values_list("pk", flat=True)
            qs = self.filter(project_id__in=projs)
        return qs


class Record(ScreenxModel):

    objects = RecordManager()

    project = models.ForeignKey("screenx.Project", on_delete=models.PROTECT)
    collection = models.ForeignKey(Collection, null=True, on_delete=models.PROTECT)
    user = models.ForeignKey(User, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    versions = models.IntegerField(default=1)
    concept = models.BooleanField(default=False)


def content_file_path(instance, filename):
    created = instance.created
    return os.path.join(
        'notebook', created.strftime("%Y"), created.strftime("%m"), instance.pk
    )


class RecordFile(ScreenxModel):

    # content = models.ForeignKey(Content, on_delete=models.PROTECT)
    id = models.CharField(max_length=32, primary_key=True)
    file = models.FileField(upload_to=content_file_path)
    name = models.CharField(max_length=255)
    type = models.CharField(max_length=64)
    created = models.DateTimeField(auto_now_add=True)
    md5hash = models.CharField(max_length=32)


class RecordVersion(ScreenxModel):

    record = models.ForeignKey(Record, on_delete=models.PROTECT)
    label = models.CharField(max_length=255)
    text = models.TextField()
    user = models.ForeignKey(User, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    latest = models.BooleanField(default=True)
    files = models.ManyToManyField(RecordFile)
    concept = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if self.concept:
            self.latest = False
        super().save(*args, **kwargs)
        if self.latest and not self.concept:
            Record.objects.filter(
                post=self.post, latest=True
            ).exclude(pk=self.pk).update(latest=False)
        if not self.concept:
            self.post.versions = self.post.content_set.filter(concept=False).count()
            self.post.save()
