from collections import defaultdict
import json

from rest_framework import serializers
from django_utils.middleware import get_current_user
from django_utils.db import query_to_dicts
from django.db.models import Q, Count, F

from api.serializers import ScreenXSerializer
from screenx.api.serializers import UserSerializer
# from screenx import utils

from sxnotebook import models
from sxnotebook.utils import RECORD_VERSION_FIELDS


class RecordVersionSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.RecordVersion

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "files" in self.fields:
            self._prepare_files()
        if "user_groups" in self.fields:
            self._prepare_user_groups()

    def _prepare_files(self):
        res = defaultdict(list)
        v2fmodel = models.RecordVersion.files.through
        for c in v2fmodel.objects.filter(
            recordversion_id__in=self.instance_ids
        ).select_related("recordfile").order_by(
            "recordfile__created"
        ).annotate(
            proj=F("recordversion__record__project_id"),
            rec=F("recordversion__record_id"),
        ):
            res[c.recordversion_id].append(
                RecordFileSerializer(
                    c.recordfile, include=["thumbnails"],
                    project=c.proj, record=c.rec
                ).data
            )
        self._files = res

    def _prepare_user_groups(self):
        res = defaultdict(list)
        Rv2Ug = models.RecordVersion.user_groups.through
        for rvid, ugid in Rv2Ug.objects.filter(
            recordversion_id__in=self.instance_ids
        ).values_list("recordversion_id", "usergroup_id"):
            res[rvid].append(ugid)
        self._user_groups = res

    files = serializers.SerializerMethodField()
    user = UserSerializer(allowed=["id", "pk", "fullname"])
    signed_by = UserSerializer()
    user_groups = serializers.SerializerMethodField()
    metadata = serializers.SerializerMethodField()

    def get_metadata(self, obj):
        # return json.dumps(obj.metadata) if obj.metadata else None
        return obj.metadata or None

    def get_files(self, obj):
        return self._files[obj.pk]

    def get_user_groups(self, obj):
        return self._user_groups[obj.pk]


class RecordSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Record

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "latest" in self.fields:
            self._prepare_latest()

        if "has_concept" in self.fields:
            self._prepare_has_concept()

        if "comments" in self.fields:
            self._prepare_comments()

    latest = serializers.SerializerMethodField()
    has_concept = serializers.SerializerMethodField()
    comments = serializers.SerializerMethodField()

    def _prepare_latest(self):
        res = {}
        rec2version = dict(models.RecordVersion.objects.filter(
            latest=True, record_id__in=self.instance_ids
        ).values_list("record_id", "pk"))
        version_map = {
            v["id"]: v for v in
            RecordVersionSerializer(
                models.RecordVersion.objects.select_related(
                    "user", "signed_by"
                ).filter(pk__in=rec2version.values()),
                many=True, include=RECORD_VERSION_FIELDS
            ).data
        }
        for rid, vid in rec2version.items():
            res[rid] = version_map[vid]
        self._latest = res

    def get_latest(self, obj):
        return self._latest[obj.pk]
        # return RecordVersionSerializer(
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
        self._has_concept = res

    def get_has_concept(self, obj):
        return self._has_concept[obj.pk]

    def _prepare_comments(self):
        res = defaultdict(int)
        for pk, count in models.Record.objects.filter(pk__in=self.instance_ids).annotate(
            count=Count("comment")
        ).values_list("pk", "count"):
            res[pk] = count or 0
        self._comments = res

    def get_comments(self, obj):
        return self._comments[obj.pk]


def collection_summary(project_id, instance_ids=None):
    res = defaultdict(lambda: {"record_count": 0, "to_sign": 0, "edited": None})
    query_models = [models.RecordVersion, models.Record, models.Collection]
    coll_filter = None
    if instance_ids:
        coll_filter = f"rec.collection_id IN ({','.join([str(i) for i in instance_ids])})"
    if coll_filter:
        rec_filter = f"({coll_filter} OR rec.collection_id IS NULL)"
    else:
        rec_filter = "rec.collection_id IS NULL"
    query = """
        SELECT rec.collection_id AS cid, COUNT(*) AS rec_count,
            MAX(rv.created) AS edited,
            SUM(CASE WHEN rv.signed_time IS NULL THEN 1 ELSE 0 END) as to_sign
        FROM {} AS rv
        LEFT JOIN {} AS rec ON rv.record_id = rec.id
        LEFT JOIN {} as coll ON rec.collection_id = coll.id
        WHERE rv.latest IS TRUE
            AND rec.deleted IS NULL
            AND {}
            AND rec.project_id = {}
        GROUP BY rec.collection_id
    """.format(
        *[m._meta.db_table for m in query_models],
        rec_filter, project_id,
        # ", ".join(str(i) for i in self.instance_ids),
    )

    for line in query_to_dicts(query):
        res[line["cid"]] = {
            "edited": line["edited"],
            "record_count": line["rec_count"],
            "to_sign": line["to_sign"]
        }

    del_rec_query = """
        SELECT rec.collection_id AS col_id, COUNT(rec.id) AS count
        FROM {} AS rec
        WHERE rec.deleted IS NOT NULL
        AND {}
        AND rec.project_id = {}
        GROUP BY rec.collection_id
    """.format(
        models.Record._meta.db_table,
        rec_filter, project_id,
    )
    for row in query_to_dicts(del_rec_query):
        res[row["col_id"]]["deleted"] = row["count"]
    return res


def has_concept(project_id, instance_ids=None):
    # 0: new record concept, 1: revision concept
    res = defaultdict(lambda: [False, False])
    if project_id:
        user = get_current_user()
        # q = Q(record__collection__isnull=True)
        q = Q()
        if instance_ids:
            q |= Q(record__collection__in=instance_ids)
        for coll_id, rec_c in models.RecordVersion.objects.filter(
            q, concept=True, user=user, record__project_id=project_id,
            record__deleted__isnull=True
        ).values_list("record__collection_id", "record__concept"):
            res[coll_id][0 if rec_c else 1] = True
    return res


class CollectionSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Collection

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "summary" in self.fields:
            self._prepare_summary()
        if "has_concept" in self.fields:
            self._prepare_has_concept()

    url = serializers.CharField()
    summary = serializers.SerializerMethodField()
    is_root_node = serializers.BooleanField()
    is_leaf_node = serializers.BooleanField()
    parent_id = serializers.IntegerField()
    has_concept = serializers.SerializerMethodField()
    to_sign = serializers.SerializerMethodField()

    @property
    def single_instance(self):
        if isinstance(self.instance, list):
            if len(self.instance):
                return self.instance[0]
            return None

        return self.instance

    def _prepare_summary(self):
        # if len(self.instance_ids) == 0:
        #     return
        inst = self.single_instance
        res = {}
        if inst:
            res = collection_summary(
                self.single_instance.project_id,
                self.instance_ids
            )
        self._summary = res

        # c2count = {}
        # for c, descs in c2descs.items():
        #     c2count[c] = sum([res[cid]["record_count"] for cid in descs])

    def get_summary(self, obj):
        return self._summary.get(obj.pk) or None

    def _prepare_has_concept(self):
        project_id = None
        if self.single_instance:
            project_id = self.single_instance.project_id
        self._has_concept = has_concept(project_id, self.instance_ids)

    def get_has_concept(self, obj):
        return self._has_concept[obj.pk]


class RecordFileSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.RecordFile

    pk = serializers.CharField()
    url = serializers.CharField()
    thumbnails = serializers.SerializerMethodField()
    json_data = serializers.CharField()

    def __init__(self, rec, *args, project=0, record=0, **kwargs):
        super().__init__(rec, *args, **kwargs)
        self.project = project
        self.record = record

    def get_thumbnails(self, obj):
        obj.project = self.project
        obj.record = self.record
        if obj.url_thumbnail_none:
            return None
        sm = obj.url_thumbnail_small(self.project, self.record)
        lg = obj.url_thumbnail_large(self.project, self.record)
        if sm or lg:
            ret = {
                "small": sm or lg,
                "large": lg or sm,
                "full": obj.url_thumbnail_full(self.project, self.record)
            }
            print(ret)
            return {
                "small": sm or lg,
                "large": lg or sm,
                "full": obj.url_thumbnail_full(self.project, self.record)
            }


class CommentSerializer(ScreenXSerializer):
    class Meta(ScreenXSerializer.Meta):
        model = models.Comment

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "replies" in self.fields:
            self._prepare_replies()

    user = UserSerializer(allowed=["id", "pk", "fullname"])
    replies = serializers.SerializerMethodField()

    def _prepare_replies(self):
        res = defaultdict(int)
        for pk, replies in models.Comment.objects.filter(pk__in=self.instance_ids).annotate(
            replies=Count("comment")
        ).values_list("pk", "replies"):
            res[pk] = replies or 0
        self._replies = res

    def get_replies(self, obj):
        return self._replies[obj.pk]
