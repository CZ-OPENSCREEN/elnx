import os
import uuid
import hashlib

from django.db import models
from django.contrib.auth import get_user_model

from screenx.models import ScreenxModel


User = get_user_model()


class Post(ScreenxModel):

    project = models.ForeignKey("screenx.Project", on_delete=models.PROTECT)
    user = models.ForeignKey(User, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    revisions = models.IntegerField(default=1)
    concept = models.BooleanField(default=False)


def content_file_path(instance, filename):
    created = instance.created
    return os.path.join(
        'notebook', created.strftime("%Y"), created.strftime("%m"), uuid.uuid4()
    )


class ContentFile(ScreenxModel):

    # content = models.ForeignKey(Content, on_delete=models.PROTECT)
    file = models.FileField(upload_to=content_file_path)
    name = models.CharField(max_length=255)
    type = models.CharField(max_length=64)
    created = models.DateTimeField(auto_now_add=True)
    md5hash = models.CharField(max_length=32)

    def save(self, *args, **kwargs):
        if not self.md5hash:
            self.file.file.seek(0)
            self.md5hash = hashlib.md5(self.file.file.read()).hexdigest()
            self.file.file.seek(0)
        super().save(*args, **kwargs)


class Content(ScreenxModel):

    post = models.ForeignKey(Post, on_delete=models.PROTECT)
    label = models.CharField(max_length=255)
    text = models.TextField()
    user = models.ForeignKey(User, on_delete=models.PROTECT)
    created = models.DateTimeField(auto_now_add=True)
    latest = models.BooleanField(default=True)
    files = models.ManyToManyField(ContentFile)
    concept = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if self.concept:
            self.latest = False
        super().save(*args, **kwargs)
        if self.latest and not self.concept:
            Content.objects.filter(
                post=self.post, latest=True
            ).exclude(pk=self.pk).update(latest=False)
        if not self.concept:
            self.post.revisions = self.post.content_set.filter(concept=False).count()
            self.post.save()
