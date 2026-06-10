import json
import logging

from django import forms
from django.utils import timezone
from django.contrib.contenttypes.models import ContentType
from taggit.models import TaggedItem

from django_utils.middleware import get_current_request
from screenx.forms import ModelField, ModelMultipleField
from screenx.models import UserGroup

from .models import RecordVersion, Record, RecordFile
from .utils import extract_uuids
from .utils_db import sanitize_html

logger = logging.getLogger(__name__)


class MissingFile(Exception):
    pass


class NoChange(Exception):
    pass


class RecordForm(forms.ModelForm):
    class Meta:
        model = RecordVersion
        fields = ["label", "text", "tags", "user_groups", "public", "metadata"]

        field_classes = {
            "user_groups": ModelMultipleField,
        }
    instance: RecordVersion

    def __init__(self, *args, concept=False, **kwargs):
        super().__init__(*args, **kwargs)
        self.concept = concept
        self.extra_files = set()
        if concept:
            for f in ["label", "text"]:
                self.fields[f].required = False

    def clean(self):
        self.instance.concept = self.concept

    def clean_text(self):
        try:
            res = sanitize_html(
                get_current_request(),
                self.cleaned_data["text"],
                upload_images=False
            )
            if res["files"]:
                self.add_error("text", "Not-uploaded files detected")
            return res["html"]
        except Exception:
            logger.info("HTML sanitization failed", exc_info=True)
            self.add_error("text", "HTML sanitization failed")
        return None

    record = ModelField(
        Record.objects.all(), widget=forms.HiddenInput(), required=False
    )

    def get_missing_files(self, obj: RecordVersion, files: set[str]):
        uuids_text = extract_uuids(obj.text)
        missing_files = uuids_text - files
        if missing_files:
            # raise MissingFile()
            self.extra_files.update(RecordFile.objects.filter(pk__in=missing_files))

    def save(self, project, collection, files: set[str], user,
             concept_version: RecordVersion | None = None
    ) -> RecordVersion:
        obj = self.instance
        concept_record = concept_version.record if concept_version else None
        self.get_missing_files(obj, files)
        obj.user = user
        if self.concept:
            obj.concept = True
            obj.modified = timezone.now()

        if self.concept and concept_record:
            record = concept_record
        else:
            record = Record(
                project=project, collection=collection, user=user, concept=self.concept
            )

        # delete concept record so creation timestamp is correct
        # recycle record ID
        crid = None
        if not self.concept and concept_record:
            assert concept_version is not None
            crid = concept_record.pk
            concept_version.delete()
            concept_record.delete()
        if crid:
            record.id = crid
        record.save()
        obj.record = record
        obj.tag_names = self.cleaned_data["tags"]
        obj.save()
        obj.user_groups.set(self.cleaned_data["user_groups"])
        return self.instance

    def update(self, record: Record, files, user,
               concept_version: RecordVersion | None = None,
    ) -> RecordVersion:
        obj = self.instance
        # uuids_text = extract_uuids(obj.text)
        # if uuids_text - files:
        #     raise MissingFile()

        self.get_missing_files(obj, files)

        if not self.concept:  # check for actual changes
            change = False
            try:
                last_version = RecordVersion.objects.values(
                    "pk", "label", "text", "public", "metadata"
                ).get(
                    record=record, latest=True
                )
            except RecordVersion.MultipleObjectsReturned:
                # NEED TO BE HANDLED WITH ACTUAL DATA!!!
                raise

            for attr in ["label", "text", "public"]:
                if last_version[attr] != getattr(obj, attr):
                    change = True
                    break
            if not change:
                lv_files = set(
                    RecordVersion.files.through.objects.filter(
                        recordversion_id=last_version["pk"]
                    ).values_list("recordfile__pk", flat=True)
                )
                change = files != lv_files

            if not change:
                ctags = TaggedItem.objects.filter(
                    content_type=ContentType.objects.get_for_model(RecordVersion),
                    object_id=last_version["pk"]
                ).values_list("tag__name", flat=True)
                change = set(self.cleaned_data["tags"]) != set(ctags)

            if not change:
                change = json.dumps(last_version["metadata"]) != json.dumps(obj.metadata)

            if not change:
                change = set(
                    UserGroup.objects.filter(recordversion=last_version["pk"])
                ) != set(self.cleaned_data["user_groups"])

            if not change:
                raise NoChange()

        obj.user = user
        obj.record = record
        if self.concept:
            obj.concept = True
            obj.modified = timezone.now()
        obj.tag_names = self.cleaned_data["tags"]
        obj.save()
        obj.user_groups.set(self.cleaned_data["user_groups"])
        if not self.concept and concept_version:
            concept_version.delete()
        return obj
