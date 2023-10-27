from collections import defaultdict
from rest_framework import serializers
from django_utils.middleware import get_current_user

from api.serializers import ScreenXSerializer
from screenx.api.serializers import UserSerializer

from sxnotebook import models


class RecordVersionSerialzier(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.RecordVersion

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "files" in self.fields:
            self._prepare_files()

    def _prepare_files(self):
        res = defaultdict(list)
        v2fmodel = models.RecordVersion.files.through
        for c in v2fmodel.objects.filter(
            recordversion_id__in=self.instance_ids
        ).select_related("recordfile").order_by("recordfile__created"):
            res[c.recordversion_id].append(
                RecordFileSerializer(c.recordfile, include=["thumbnails"]).data
            )
        self._files = res

    files = serializers.SerializerMethodField()
    signed_by = UserSerializer()

    def get_files(self, obj):
        return self._files[obj.pk]


class RecordSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Record

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "latest" in self.fields:
            self._prepare_latest()

        if "has_concept" in self.fields:
            self._prepare_has_concept()

    latest = serializers.SerializerMethodField()
    has_concept = serializers.SerializerMethodField()

    def _prepare_latest(self):
        res = {}
        rec2version = dict(models.RecordVersion.objects.filter(
            latest=True, record_id__in=self.instance_ids
        ).values_list("record_id", "pk"))
        version_map = {
            v["id"]: v for v in
            RecordVersionSerialzier(
                models.RecordVersion.objects.filter(pk__in=rec2version.values()),
                many=True, include=["files", "signed_by"]
            ).data
        }
        for rid, vid in rec2version.items():
            res[rid] = version_map[vid]

    def get_latest(self, obj):
        return RecordVersionSerialzier(
            obj.recordversion_set.get(latest=True),
            include=["files", "signed_by"]
        ).data

    def _prepare_has_concept(self):
        res = defaultdict(lambda: False)
        user = get_current_user()
        for recid in models.RecordVersion.objects.filter(
            concept=True, user=user
        ).values_list("record_id", flat=True):
            res[recid] = True
        self._has_concet = res

    def get_has_concept(self, obj):
        return self._has_concet[obj.pk]


class CollectionSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Collection

    url = serializers.CharField()
    summary = serializers.SerializerMethodField()
    is_root_node = serializers.BooleanField()
    is_leaf_node = serializers.BooleanField()
    parent_id = serializers.IntegerField()

    def get_summary(self, obj):
        records = models.RecordVersion.objects.filter(
            record__collection=obj,
            latest=True,
            concept=False
        ).order_by("-created")
        return {
            "edited": records[0].created,
            "record_count": len(records)
        } if len(records) else None


class RecordFileSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.RecordFile

    pk = serializers.CharField()
    url = serializers.CharField()
    thumbnails = serializers.SerializerMethodField()

    def get_thumbnails(self, obj):
        sm = obj.url_thumbnail_small
        lg = obj.url_thumbnail_large
        if sm or lg:
            return {
                "small": sm or lg,
                "large": lg or sm,
            }
