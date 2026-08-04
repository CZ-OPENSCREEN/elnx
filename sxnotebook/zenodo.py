import json
import logging
import re
from typing import Iterable, NamedTuple


from django.http import (
    Http404, HttpRequest, JsonResponse,
    HttpResponseNotFound
)
from django.core.exceptions import ValidationError
from django.db import transaction

from screenx.utils_user_data import validate_orcid

from . import models
from .tasks import publish_to_zenodo_task
from .constants import (
    ZENODO_UPLOAD_TYPES, ZENODO_ACCESS_RIGHTS, ZENODO_PUBLICATION_TYPES,
    ZENODO_IMAGE_TYPES, ZENODO_EXTRA_METADATA
)


logger = logging.getLogger(__name__)


def get_zenodo_upload(req: HttpRequest, record_id):
    uploads = models.ZenodoUpload.objects.filter(
        version__record_id=record_id,
        url__isnull=False
    ).order_by('-id')

    data = []

    for u in uploads:
        user = u.user
        if user.first_name and user.last_name:
            user_name = f"{user.first_name} {user.last_name}".strip()
        else:
            user_name = user.username

        data.append({
            "id": u.id,
            "url": u.url,
            "title": u.title,
            "user": user_name,
            "created": u.created.isoformat(),
            "draft": u.draft,
        })

    return JsonResponse(data, safe=False)


def get_zenodo_choices(req: HttpRequest, field_name: str):
    ZENODO_CHOICES = {
        "upload_type": ZENODO_UPLOAD_TYPES,
        "access_right": ZENODO_ACCESS_RIGHTS,
        "publication_type": ZENODO_PUBLICATION_TYPES,
        "image_type": ZENODO_IMAGE_TYPES,
    }

    if field_name not in ZENODO_CHOICES:
        return HttpResponseNotFound()

    choices = ZENODO_CHOICES[field_name]

    return JsonResponse({
        field_name: [
            {"value": value, "label": label}
            for value, label in choices
        ]
    })


def get_zenodo_extra_metadata(req):
    return JsonResponse({
        "fields": ZENODO_EXTRA_METADATA
    })


@transaction.atomic
def start_zenodo_upload(req, version_id):
    try:
        version = models.RecordVersion.objects.get(pk=version_id)
    except models.RecordVersion.DoesNotExist as e:
        raise Http404("Record version not found") from e

    upload = models.ZenodoUpload.objects.filter(version_id=version_id, url__isnull=True).first()

    if not upload:
        creators = _create_creators(version)
        upload = models.ZenodoUpload.objects.create(
            version=version,
            user=version.user,
            creators=creators,
            title=version.label,
            description=version.text,
        )

    return JsonResponse({
        "status": True,
        "upload": upload.as_json(follow_fk=False, attachments=False),
    })


def _create_creators(version: models.RecordVersion):
    def creator_name(user):
        if user.first_name and user.last_name:
            return f"{user.last_name}, {user.first_name}"
        return user.username

    def creator_organizations(user):
        organizations = user.organizations.all()
        return [org.name for org in organizations if org.name != "None"]

    def creator(user):
        organizations = creator_organizations(user)
        return {
            "name": creator_name(user),
            "organizations": organizations,
            "affiliation": organizations[0] if organizations else None,
            "orcid": user.orcid,
            "validated_orcid": True if user.orcid else False,
        }

    record = version.record
    project = record.project
    assert project is not None
    other_roles = project.projectrole_set.all()

    creators = [creator(version.user)]

    for role in other_roles:
        user = role.user
        if user != version.user:
            creators.append(creator(user))

    return creators


@transaction.atomic
def publish_to_zenodo(req: HttpRequest, upload_id: int):
    try:
        upload = models.ZenodoUpload.objects.get(pk=upload_id)
    except models.ZenodoUpload.DoesNotExist as e:
        raise Http404("Zenodo upload not found") from e

    try:
        data = json.loads(req.body.decode('utf-8'))
    except json.JSONDecodeError:
        return JsonResponse({"status": False, "message": "Invalid JSON"}, status=400)

    fields = ["title", "description", "upload_type", "access_right", "creators", "extra_metadata", "draft"]

    new_upload = models.ZenodoUpload(
        version=upload.version,
        user=upload.user,
    )
    _set_allowed_fields(upload, new_upload, data, fields)
    try:
        _validate_allowed_fields(new_upload)
    except ValidationError as e:
        return JsonResponse(
            {"status": False, "message": e.messages[0] if hasattr(e, 'messages') else str(e)},
            status=400)
    new_upload.save()

    try:
        sandbox = _get_sandbox(new_upload)
        url = publish_to_zenodo_task(new_upload.pk, sandbox)
    except Exception as e:
        logger.exception("publish_to_zenodo failed (upload_id=%s, new_upload=%s)", upload_id, new_upload.pk)
        return JsonResponse({"status": False, "message": str(e)}, status=500)

    return JsonResponse({
        "status": True,
        "url": url,
    })


def _set_allowed_fields(upload: models.ZenodoUpload, new_upload: models.ZenodoUpload, data, fields: list[str]):
    for field in fields:
        if field in data:
            setattr(new_upload, field, data[field])
        else:
            setattr(new_upload, field, getattr(upload, field))


def _validate_allowed_fields(upload: models.ZenodoUpload):
    if not upload.title:
        raise ValidationError("Title is required")
    if not upload.description:
        raise ValidationError("Description is required")
    if not upload.upload_type:
        raise ValidationError("Upload type is required")
    if not upload.access_right:
        raise ValidationError("Access right is required")
    if not upload.creators or not isinstance(upload.creators, list) or len(upload.creators) == 0:
        raise ValidationError("At least one creator is required")

    for creator in upload.creators:
        if not creator.get("name"):
            raise ValidationError("Each creator must have a name")
        if creator.get("orcid") and creator.get("validated_orcid") is False:
            validate_orcid(creator["orcid"])

    if upload.upload_type == "publication":
        if not upload.extra_metadata.get("publication_type"):
            raise ValidationError("Publication type is required for publication upload type")

    if upload.upload_type == "image":
        if not upload.extra_metadata.get("image_type"):
            raise ValidationError("Image type is required for image upload type")

    if upload.access_right == "embargoed":
        if not upload.extra_metadata.get("embargo_date"):
            raise ValidationError("Embargo date is required for embargoed access right")

    if upload.extra_metadata:
        if upload.extra_metadata.get("doi"):
            doi = upload.extra_metadata["doi"]
            if not re.match(r"^10.\d{4,9}/[-._;()/:A-Z0-9]+$", doi, re.IGNORECASE):
                raise ValidationError("Invalid DOI format")


def _get_sandbox(upload):
    return upload.extra_metadata.get("sandbox")
