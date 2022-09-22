import os
from collections import defaultdict

from rest_framework import serializers
from django.urls import reverse
from taggit import models as tg_models
from django.contrib.contenttypes.models import ContentType

from .. import models
from api.serializers import ScreenXSerializer


class UserSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.User

    fullname = serializers.CharField(read_only=True)


class OrganizationSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Organization
        # default_fields = [*ScreenXSerializer.Meta.default_fields, 'name']
        # fields = [*ScreenXSerializer.Meta.fields, 'name']


class EventSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Event


class EventMixin(serializers.Serializer):
    events = serializers.SerializerMethodField()

    def _prepare_events(self):
        res = defaultdict(list)
        for evt in models.Event.objects.filter(
            object_id__in=self.instance_ids,
            objecttype=ContentType.objects.get_for_model(self.Meta.model)
        ).order_by("start", "end"):
            res[evt.object_id].append(evt)
        self._events_cache = res

    def get_events(self, obj):
        if hasattr(self, "_events_cache"):
            evts = self._events_cache[obj.pk]
        else:
            evts = models.Event.get_events(obj)
        return EventSerializer(
            evts, many=True
        ).data


class AttachmentSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Attachment

    filename = serializers.SerializerMethodField()

    def get_filename(self, obj):
        return os.path.split(obj.file.name)[1]

    url = serializers.SerializerMethodField()

    def get_url(self, obj):
        return reverse("get-attachment", args=(obj.pk, ))


class AttachmentMixin(serializers.Serializer):
    attachments = serializers.SerializerMethodField()

    def get_attachments(self, obj):
        return AttachmentSerializer(
            models.Attachment.get_attachments(obj),
            many=True, include=("url", "filename",), exclude=("file")
        ).data

    def update(self, instance, validated_data):
        super().update(instance, validated_data)

        attachments = set(a["id"] for a in self.initial_data["attachments"] if "id" in a)
        for r in models.Attachment.get_attachments(instance):
            if r.pk not in attachments:
                r.delete()

        return instance


class TagsMixin(serializers.Serializer):
    tags = serializers.SerializerMethodField()

    def get_tags(self, obj):
        if hasattr(self, "object_tags"):
            return self.object_tags.get(obj.pk) or []
        else:
            return obj.tags.names()

    def _prepare_tags(self):
        obj2tags = defaultdict(list)

        ct = ContentType.objects.get_for_model(self.Meta.model)
        for oid, tag in tg_models.TaggedItem.objects.filter(
            object_id__in=self.instance_ids, content_type=ct
        ).values_list("object_id", "tag__name"):
            obj2tags[oid].append(tag)
        self.object_tags = obj2tags


class ManufacturerSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Manufacturer
