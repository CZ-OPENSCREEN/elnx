from collections import defaultdict
from rest_framework import serializers
from django_utils.middleware import get_current_user
from django_utils.db import query_to_dicts

from api.serializers import ScreenXSerializer
from screenx.api.serializers import UserSerializer, TagsMixin
from screenx import utils

from sxnotebook import models
from sxnotebook.utils import RECORD_VERSION_FIELDS


class RecordVersionSerialzier(ScreenXSerializer, TagsMixin):
    class Meta(ScreenXSerializer.Meta):
        model = models.RecordVersion

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "files" in self.fields:
            self._prepare_files()
        if "tags" in self.fields:
            self._prepare_tags()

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
    user = UserSerializer(allowed=["id", "pk", "fullname"])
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
                models.RecordVersion.objects.select_related(
                    "user", "signed_by",
                ).filter(pk__in=rec2version.values()),
                many=True, include=RECORD_VERSION_FIELDS
            ).data
        }
        for rid, vid in rec2version.items():
            res[rid] = version_map[vid]
        self._latest = res

    def get_latest(self, obj):
        return self._latest[obj.pk]
        # return RecordVersionSerialzier(
        #     obj.recordversion_set.get(latest=True),
        #     include=RECORD_VERSION_FIELDS
        # ).data

    def _prepare_has_concept(self):
        res = defaultdict(lambda: False)
        user = get_current_user()
        for recid in models.RecordVersion.objects.filter(
            concept=True, user=user, record_id__in=self.instance_ids
        ).values_list("record_id", flat=True):
            res[recid] = True
        self._has_concet = res

    def get_has_concept(self, obj):
        return self._has_concet[obj.pk]


class CollectionSerializer(ScreenXSerializer, TagsMixin):
    class Meta(ScreenXSerializer.Meta):
        model = models.Collection

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "summary" in self.fields:
            self._prepare_summary()
        if "has_concept" in self.fields:
            self._prepare_has_concept()
        if "tags" in self.fields:
            self._prepare_tags()

    url = serializers.CharField()
    summary = serializers.SerializerMethodField()
    is_root_node = serializers.BooleanField()
    is_leaf_node = serializers.BooleanField()
    parent_id = serializers.IntegerField()
    has_concept = serializers.SerializerMethodField()
    to_sign = serializers.SerializerMethodField()

    def _prepare_summary(self):
        res = {}
        self._summary = res
        if len(self.instance_ids) == 0:
            return
        query_models = [models.RecordVersion, models.Record]

        # c2descs = {}

        # for i in self.instance_ids:
        #     cobj = models.Collection.objects.get(pk=i)
        #     desc = cobj.get_descendants(include_self=True)
        #     c2descs[i] = utils.setify(desc, "pk")

        query = """
            SELECT rec.collection_id AS cid, COUNT(rec.collection_id) AS rec_count,
                MAX(rv.created) AS edited,
                SUM(CASE WHEN rv.signed_time IS NULL THEN 1 ELSE 0 END) as to_sign
            FROM {0} AS rv
            LEFT JOIN {1} AS rec ON rv.record_id = rec.id
            WHERE rv.latest IS TRUE AND rec.collection_id IN ({2})
            GROUP BY rec.collection_id
        """.format(
            *[m._meta.db_table for m in query_models],
            ", ".join(str(i) for i in self.instance_ids)
        )
        for line in query_to_dicts(query):
            res[line["cid"]] = {
                "edited": line["edited"],
                "record_count": line["rec_count"],
                "to_sign": line["to_sign"]
            }

        del_rec_query = """
            SELECT rec.collection_id AS col_id, COUNT(rec.id) AS count
            FROM {0} AS rec
            WHERE rec.deleted IS NOT NULL
            AND rec.collection_id IN ({1})
            GROUP BY rec.collection_id
        """.format(
            models.Record._meta.db_table,
            ", ".join(str(i) for i in self.instance_ids)
        )
        for row in query_to_dicts(del_rec_query):
            res[row["col_id"]]["deleted"] = row["count"]

        # c2count = {}
        # for c, descs in c2descs.items():
        #     c2count[c] = sum([res[cid]["record_count"] for cid in descs])

    def get_summary(self, obj):
        return self._summary.get(obj.pk) or None

    def _prepare_has_concept(self):
        # 0: new record concept, 1: revision concept
        res = defaultdict(lambda: [False, False])
        user = get_current_user()
        for coll_id, rec_c in models.RecordVersion.objects.filter(
            concept=True, user=user,
            record__collection__in=self.instance_ids
        ).values_list("record__collection_id", "record__concept",):
            res[coll_id][0 if rec_c else 1] = True
        self._has_concet = res

    def get_has_concept(self, obj):
        return self._has_concet[obj.pk]


class RecordFileSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.RecordFile

    pk = serializers.CharField()
    url = serializers.CharField()
    thumbnails = serializers.SerializerMethodField()
    json_data = serializers.CharField()

    def get_thumbnails(self, obj):
        sm = obj.url_thumbnail_small
        lg = obj.url_thumbnail_large
        if sm or lg:
            return {
                "small": sm or lg,
                "large": lg or sm,
            }
