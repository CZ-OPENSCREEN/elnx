import datetime
import os
import json
import abc
from collections import defaultdict
from typing import Any, Callable, Literal, Iterable
import secrets
import uuid

from django.utils import crypto
from ModelTracker.Tracker import ModelTracker
from django_utils.db import QuerySet
from taggit.managers import TaggableManager

from django_utils.middleware import get_current_user
from django_utils.middleware import get_current_request

from django.db import models
from django.contrib.auth import models as auth_models
from django.contrib.contenttypes import models as ctt_models
from django.contrib.contenttypes import fields as ctt_fields
from django.conf import settings
from django.core import signing
from django.core.files import File
from django.urls import reverse
from django.core.validators import RegexValidator
from django.contrib.postgres.fields import ArrayField
from django.utils.functional import cached_property
from django.apps import apps

from ontology.models_base import ParameterTypeBase, ParameterBase as OntologyParameterBase

from screenx.file_utils import join_path, sanitize_filename
from screenx.utils import get_next_id
from sxmetadata.base import MetadataModel

# try:
#     from ontology.utils import get_ontology
# except ImportError:
#     def get_ontology(*args, **kwargs):
#         raise Exception("Ontology is not installed")

REGISTRATION_SALT = getattr(settings, 'REGISTRATION_SALT', 'registration')


def object2json(obj, follow_fk=True, attachments=True, include_labels=True):
    res = {}
    labels = {}
    for field in obj._meta.fields:
        add = False
        if isinstance(field, models.ForeignKey):
            fobj = getattr(obj, field.name)
            if fobj is None:
                res[field.name] = None
                add = True
            elif follow_fk and fobj:
                if hasattr(fobj, "as_json"):
                    add = True
                    res[field.name] = fobj.as_json(False, attachments, include_labels)
                else:
                    add = True
                    res[field.name] = {"pk": fobj.pk}
        else:
            val = getattr(obj, field.name)
            if isinstance(field, models.JSONField):
                add = True
                res[field.name] = val
            elif isinstance(val, (str, int, float, bool)):
                add = True
                res[field.name] = val
            elif isinstance(val, (datetime.datetime)):
                add = True
                res[field.name] = val.isoformat()
            elif isinstance(val, dict):
                add = True
                res[field.name] = json.dumps(val)
            else:
                add = True
                res[field.name] = None
        if add:
            labels[field.name] = str(field.verbose_name)
    res["_label"] = str(obj)
    if include_labels:
        res["_labels"] = labels
    res["pk"] = obj.pk
    if attachments:
        res["attachments"] = [a.as_json() for a in Attachment.get_attachments(obj)]
    return res


def field_to_component(field):
    cls = type(field)
    if issubclass(cls, models.ForeignKey):
        if issubclass(field.related_model, ScreenxModel):
            return field.related_model.component
        else:
            return "ForeignKey"
    elif issubclass(cls, models.CharField):
        return "String"
    elif issubclass(cls, models.TextField):
        return "Text"
    elif issubclass(cls, models.IntegerField):
        return "Integer"
    elif issubclass(cls, models.FloatField):
        return "Float"
    elif issubclass(cls, models.DateField):
        return "Date"
    elif issubclass(cls, models.DateTimeField):
        return "DateTime"
    else:
        return "WhoKnows"


def fields(cls):
    return {
        f.name: {
            "label": f.related_name if isinstance(f, (models.ManyToOneRel,)) else f.verbose_name,
            "fk": isinstance(f, models.ForeignKey),
            "component": field_to_component(f)
        } for f in cls._meta.get_fields()
    }

class AutocompleteConfig:
    """
    Configures how should model autocomplete work for this model:

    :fields: List of fields for full-text search
    :serializer: Serializer class to use for output (may be a string to solve cycli)
         Two values have a special meaning:
          - "auto" - equivalent to "{app}.api.serializers.{ModelName}Serializer"
          - "pk_label" - will only return {"pk": o.id, "_label": str(o)}
    :serializer_params: **kwargs of for the serializer
    :id_fields: List of fields for exact match search (i.e. numerical IDs)
    :allowed_filters: Keys allowed in prefilter and prefilter_exclude
    :perms: Required permissions to access the autocomplete
            If None, "{app}.view_{model_name}" is required
    :filter: QuerySet filter applied to all autocomplete operation
             (may be used to restrict permissions)
    """
    def __init__(self,
                 fields: list[str],
                 serializer: str | type | Literal['auto', 'pk_label'] = 'pk_label',
                 serializer_params: dict[str, Any] = None,
                 id_fields: list[str] = ["pk"],
                 allowed_filters: Iterable[str] = tuple(),
                 order_by: None | str = None,
                 perms: None | list[str] | Literal["anyone"] = None,
                 filter: Callable[[QuerySet], QuerySet] = lambda q: q):
        self.serializer = serializer
        self.serializer_params = serializer_params or {}
        self.fields = fields
        self.id_fields = id_fields
        self.allowed_filters = set(allowed_filters)
        self.order_by = order_by
        self.perms = perms
        self.filter = filter

    def validate_filter(self, filter: dict[str, Any]) -> dict[str, Any]:
        for k in filter:
            if k != "pk__in" and k != "pk" and k not in self.allowed_filters:
                raise Exception(f"Filter {k} is not supported. It must be added to the autocomplete_config.allowed_prefilters list.")
        return filter



class ScreenxModel(models.Model):

    class Meta:
        abstract = True
    component = "DefaultForeignKey"

    autocomplete_config: None | AutocompleteConfig = None

    tags = TaggableManager(help_text="", blank=True)

    @classmethod
    def fields(cls, include=None, exclude=None):
        include = include or []
        exclude = include or []
        labels = {}
        include += [f.name for f in cls._meta.fields]
        for f in cls._meta.get_fields():
            if f.name in include and f.name not in exclude:
                labels[f.name] = {
                    "label": (
                        f.related_name if isinstance(
                            f, (models.ManyToOneRel, models.ManyToManyRel)
                        ) else f.verbose_name
                    ),
                    "fk": isinstance(f, (models.ForeignKey, models.ManyToManyField)),
                }
        return labels

    def as_json(self, follow_fk=True, attachments=True, include_labels=True):
        return object2json(self, follow_fk, attachments, include_labels)
        # res = {}
        # labels = {}
        # for field in self._meta.fields:
        #     add = False
        #     if isinstance(field, models.ForeignKey):
        #         fobj = getattr(self, field.name)
        #         if fobj is None:
        #             res[field.name] = None
        #             add = True
        #         elif follow_fk and fobj:
        #             if hasattr(fobj, "as_json"):
        #                 add = True
        #                 res[field.name] = fobj.as_json(False, attachments, include_labels)
        #             else:
        #                 add = True
        #                 res[field.name] = {"pk": fobj.pk}
        #     else:
        #         val = getattr(self, field.name)
        #         if isinstance(field, models.JSONField):
        #             add = True
        #             res[field.name] = val
        #         elif isinstance(val, (str, int, float, bool)):
        #             add = True
        #             res[field.name] = val
        #         elif isinstance(val, (datetime.datetime)):
        #             add = True
        #             res[field.name] = val.isoformat()
        #         elif isinstance(val, dict):
        #             add = True
        #             res[field.name] = json.dumps(val)
        #         else:
        #             add = True
        #             res[field.name] = None
        #     if add:
        #         labels[field.name] = str(field.verbose_name)
        # res["_label"] = str(self)
        # if include_labels:
        #     res["_labels"] = labels
        # res["pk"] = self.pk
        # if attachments:
        #     res["attachments"] = [a.as_json() for a in Attachment.get_attachments(self)]
        # return res


class Timestamps(ScreenxModel):
    class Meta:
        abstract = True

    created = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date created",
    )
    modified = models.DateTimeField(
        auto_now=True,
        verbose_name="Date modified",
    )


class Organization(ScreenxModel):
    autocomplete_config = AutocompleteConfig(["name"], perms=["screenx.view_user"])

    name = models.CharField(max_length=255)

    def __str__(self):
        return self.name


class UserGroupManager(models.Manager):

    def get_by_natural_key(self, name):
        return self.get(name=name)


class UserGroup(ScreenxModel):
    autocomplete_config = AutocompleteConfig(
        ["name", "description"],
        allowed_filters={"user"},
        perms=["screenx.view_user"]
    )

    objects = UserGroupManager()

    name = models.CharField(max_length=128)
    short_name = models.CharField(max_length=64, blank=True)
    description = models.TextField(blank=True)
    settings = models.JSONField(default=dict)

    def get_settings(self, *stngs):
        from .views_usergroups import group_settings
        res = []
        for s in stngs:
            if (
                self.settings
                and "settings" in self.settings
                and s in self.settings["settings"]
            ):
                res.append(self.settings["settings"][s])
            else:
                default = False
                for gss in group_settings.settings.values():
                    for gs in gss:
                        if gs["name"] == s:
                            res.append(gs["default"])
                            default = True
                            break
                if not default:
                    res.append(None)
        if len(stngs) == 1:
            return res[0]
        return res

    def __str__(self):
        return self.name

    def natural_key(self):
        return (self.name,)


class UserToGroup(ScreenxModel):
    user = models.ForeignKey("User", on_delete=models.CASCADE)
    usergroup = models.ForeignKey("UserGroup", on_delete=models.CASCADE)
    head = models.BooleanField(default=False)
    tags = None


class UserManager(auth_models.UserManager):

    def get_by_natural_key(self, username):
        return self.get(username=username)


class User(ScreenxModel, auth_models.AbstractUser):
    # all users should see everyone one
    autocomplete_config = AutocompleteConfig(
        ["first_name", "last_name", "username"],
        'screenx.api.serializers.UserSerializer',
        {"exclude": ["phone_numbers"], "include": ["groups"]},
        id_fields=["pk", "email"],
    )

    objects = UserManager()

    # default is 128, which is too small for scrypt/argon2 hashes (well, the config included in hashes)
    password = models.CharField("password", max_length=256) # we have to increase the max_length from default

    email = models.EmailField(
        blank=True,
        unique=True,
        null=True,
        default=None
    )

    phone_regex = RegexValidator(
        regex=r'^\+?1?\d{9,15}$',
        message=(
            "Phone number must be entered in the format: '+999999999'. Up to 15 digits allowed."
        )
    )

    phone_numbers = ArrayField(
        models.CharField(validators=[phone_regex], max_length=17),  # Validators should be a list
        default=list,
        blank=True
    )

    url = models.URLField(blank=True)

    orcid = models.CharField(blank=True, max_length=19)

    organizations = models.ManyToManyField(Organization, blank=True)

    twofa = models.CharField(max_length=40, null=True, blank=True)

    class TwofaMethods(models.TextChoices):
        email = "email", "E-mail"
        auth = "auth", "Authenticator"

    twofa_method = models.CharField(
        choices=TwofaMethods.choices,
        max_length=16,
        default=TwofaMethods.email,
        verbose_name="Two-factor verification method",
    )

    ldap = models.BooleanField(default=False)

    user_groups = models.ManyToManyField(UserGroup, through=UserToGroup)

    settings = models.JSONField(blank=True, default=dict)

    def get_settings(self, *stngs):
        res = []
        for s in stngs:
            if (
                self.settings
                and "settings" in self.settings
                and s in self.settings["settings"]
            ):
                res.append(self.settings["settings"][s])
            else:
                res.append(None)
        if len(stngs) == 1:
            return res[0]
        return res

    def has_usable_password(self):
        if self.ldap:
            return False
        return super().has_usable_password()

    @property
    def fullname(self):
        names = [x for x in [self.first_name, self.last_name] if x]
        if names:
            return " ".join(names)
        else:
            return self.username

    def __str__(self):
        return self.fullname or self.username

    # Could be solved with new field class as mentioned at
    # https://medium.com/@bramblexu/django-allow-null-for-certain-model-filed-with-blank-and-null-b0f402eeca7e
    # AbstractUser has some BaseUseManager
    # which call normalize_email method that changes None to ''
    def save(self, *args, **kwargs):
        if self.email == '':
            self.email = None
        super().save(*args, **kwargs)

    def get_activation_key(self):
        """
        Generate the activation key which will be emailed to the user.
        """
        return signing.dumps(
            obj=self.get_username(),
            salt=REGISTRATION_SALT
        )

    def get_activation_url(self):
        return f"""{get_current_request().build_absolute_uri('/')[:-1].strip("/")}{reverse(
            'users:activate', kwargs={'activation_key': self.get_activation_key()}
        )}"""

    def natural_key(self):
        return (self.username, )
    # natural_key.dependencies = ['users.organization']

    def as_json(self, follow_fk=True, attachments=False, include_labels=True):
        res = super().as_json(attachments, include_labels)
        del res["_labels"]["password"]
        del res["password"]
        res["fullname"] = self.fullname
        res["organizations"] = [org.as_json(follow_fk=False) for org in self.organizations.all()]
        return res

    @property
    def is_supervisor(self):
        return self.has_perm("add_project")

    @property
    def is_screener(self):
        return self.has_perm("add_experiment")


class LoginVerification(models.Model):

    user = models.ForeignKey(User, on_delete=models.CASCADE)

    created = models.DateTimeField(auto_now_add=True)

    code_hmac = models.BinaryField()
    code_hmac_salt = models.BinaryField()

    is_used = models.BooleanField(default=False)

    # unlock code is sent to allow login after a certain amount of failed 2FA attempts
    is_unlock = models.BooleanField(default=False)

    def set_code(self, code: str):
        # store the HMAC to protect against online DB leaks (we have a history with filter(**req.GET))
        self.code_hmac_salt = secrets.token_bytes(16)
        self.code_hmac = crypto.salted_hmac(self.code_hmac_salt, code, algorithm="sha256").digest()

    def verify_code(self, code: str):
        hmac = crypto.salted_hmac(self.code_hmac_salt, code, algorithm="sha256").digest()
        return hmac == bytes(self.code_hmac)

    def expires(self) -> datetime.datetime:
        return self.created + datetime.timedelta(minutes=2)

    @staticmethod
    def create(user, code, is_unlock=False):
        lv = LoginVerification(user=user, is_unlock=is_unlock)
        lv.set_code(code)
        lv.save()
        return lv


class LoginAttemptKind(models.TextChoices):
    ok = "ok", "OK"
    ok_unlocked = "ok_unlocked", "OK: 2FA unlocked"
    failed_password = "failed_password", "Failed password"
    failed_twofa_code = "failed_twofa_code", "Failed 2FA"
    failed_unlock_code = "failed_unlock_code", "Failed 2FA unlock"

class LoginAttempt(models.Model):
    class Meta:
        indexes = [
            models.Index(fields=['user', 'id'],
                         condition=~models.Q(kind=LoginAttemptKind.failed_password),
                         name="ix_loginattempt_pass_ok")
        ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True)
    username = models.TextField()
    created = models.DateTimeField(auto_now_add=True)
    kind = models.CharField(choices=LoginAttemptKind.choices)
    # from_ip = models.TextField() # TODO: how to implement this behind the sketchy proxy?

# class ParameterBase(models.Model):
#
#     class Meta:
#         abstract = True
#
#     name = models.CharField(
#         max_length=128,
#         default="",
#     )
#
#     ontology = models.CharField(
#         max_length=128,
#         null=True,
#         blank=True
#     )
#
#     iri = models.CharField(
#         max_length=255,
#         null=True,
#         blank=True
#     )
#
#     label = models.CharField(
#         max_length=255,
#         default="",
#     )
#
#     group = models.CharField(
#         max_length=255,
#         default="",
#         blank=True
#     )
#
#     def as_json(self):
#         res = {}
#         for n in ["id", "name", "ontology", "iri", "label"]:
#             res[n] = getattr(self, n)
#         if self.ontology and self.iri:
#             get_accession = get_ontology(self.ontology)["accession"]
#             ontology = get_ontology(self.ontology)["ontology"]
#             term = ontology[self.iri]
#             accession = None
#             try:
#                 accession = term.id.first()
#             except AttributeError:
#                 accession = get_accession(self.iri)
#             res["accession"] = accession
#
#         return res


class Role(models.Model):
    class Meta:
        abstract = True

    class Roles(models.TextChoices):
        pass

    role = models.CharField(max_length=255, choices=Roles.choices)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    organization = models.ForeignKey(Organization, on_delete=models.CASCADE, null=True)

    def as_json(self, follow_fk=True):
        res = {"pk": self.pk}
        for field in self._meta.fields:
            if isinstance(field, models.ForeignKey):
                fobj = getattr(self, field.name)
                if hasattr(fobj, "as_json"):
                    # add = True
                    res[field.name] = fobj.as_json(follow_fk=False)
            else:
                res[field.name] = getattr(self, field.name)
        return res


# class ParameterBase(models.Model):
#
#     class Meta:
#         abstract = True
#
#     name = models.CharField(
#         max_length=128,
#         default="",
#     )
#
#     ontology = models.CharField(
#         max_length=128,
#         null=True,
#         blank=True
#     )
#
#     iri = models.CharField(
#         max_length=255,
#         null=True,
#         blank=True
#     )
#
#     label = models.CharField(
#         max_length=255,
#         default="",
#     )
#
#     group = models.CharField(
#         max_length=255,
#         default="",
#         blank=True
#     )
#
#     def as_json(self):
#         from ontology.utils import get_ontology
#         res = {}
#         for n in ["id", "name", "ontology", "iri", "label"]:
#             res[n] = getattr(self, n)
#         if self.ontology and self.iri:
#             get_accession = get_ontology(self.ontology)["accession"]
#             ontology = get_ontology(self.ontology)["ontology"]
#             term = ontology[self.iri]
#             accession = None
#             try:
#                 accession = term.id.first()
#             except AttributeError:
#                 accession = get_accession(self.iri)
#             res["accession"] = accession
#
#         return res


def filefiled_split_by_object(instance, filename):
    ct = instance.objecttype
    obj_model = ct.model_class()
    dedup_id = instance.pk or uuid.uuid4()
    filename = sanitize_filename(filename, prefix=f"a{dedup_id}_", suffix=".bin", basename=True)
    return join_path(
        'attachments', obj_model.__name__, str(instance.object_id), filename
    )


class Attachment(ScreenxModel):
    class Meta:
        indexes = [
            models.Index(fields=['objecttype', 'object_id', 'name'])
        ]

    objecttype = models.ForeignKey(ctt_models.ContentType, on_delete=models.CASCADE,)
    object_id = models.PositiveIntegerField()
    object = ctt_fields.GenericForeignKey('objecttype', 'object_id')

    file = models.FileField(
        blank=False,
        null=False,
        upload_to=filefiled_split_by_object,
    )
    type = models.CharField(
        help_text="A short description of the attachment type (e.g. LCMS, NMR, et.c)",
        blank=True,
        max_length=40,
    )
    name = models.CharField(
        help_text="The user-supplied file name",
        max_length=256
    )

    content_type = models.CharField(max_length=256, blank=True, null=True)

    @classmethod
    def add_attachment(
        cls, obj, of, filename=None, attachment_type="", ignore_existing=False,
        rename=False, content_type=None
    ):
        fn = os.path.basename(filename or of.name)

        if not ignore_existing:
            fne, ext = os.path.splitext(fn)
            existing_names = Attachment.get_attachments(obj, {"name__startswith":fne}).values_list('name', 'file')
            existing_names = {name or os.path.basename(path) for (name, path) in existing_names}
            if fn in existing_names:
                if rename:
                    i = 1
                    fne, ext = os.path.splitext(fn)
                    while fn in existing_names:
                        fn = f"{fne}_{i}{ext}"
                        i += 1
                else:
                    raise Exception(f"File with name '{fn}' already exists for this object")

        djfile = File(of, fn)
        # ID is used in filename for name conflict avoidance
        id = get_next_id(cls)
        fa = cls(pk=id, object=obj, file=djfile, type=attachment_type, content_type=content_type, name=fn)
        fa.save()

        return fa

    @classmethod
    def get_attachments(cls, obj, filters=None) -> models.QuerySet['Attachment']:
        """
        Returns list of all attachmnents to given object

        @obj - object
        @filters - dict of ORM filters
        """

        if filters is None:
            filters = {}

        filters.update({
            "object_id": obj.pk,
            "objecttype": ctt_models.ContentType.objects.get_for_model(obj.__class__),
        })

        atts = cls.objects.filter(**filters)
        return atts

    def rename(self, name):
        self.name = os.path.basename(name)
        old_path = join_path(settings.MEDIA_ROOT, self.file.name)
        new_path = filefiled_split_by_object(self, name)
        if os.path.exists(new_path):
            raise Exception(
                f"File with name '{name}' already exists for this object"
            )

        self.file.name = new_path
        self.save()
        os.rename(old_path, join_path(settings.MEDIA_ROOT, new_path))

    def as_json(self, *args):
        return {
            "pk": self.pk,
            "id": self.pk,
            "type": self.type,
            "filename": self.name,
            "content_type": self.content_type,
            "_label": str(self),
        }

    def __str__(self):
        return self.name or os.path.basename(self.file.name)

    def delete(self, using=None, keep_parents=False):
        if Attachment.objects.filter(file=self.file).count() == 1:
            self.file.delete()
        super().delete(using, keep_parents)


class Event(ScreenxModel):

    objecttype = models.ForeignKey(ctt_models.ContentType, on_delete=models.CASCADE,)
    object_id = models.PositiveIntegerField()
    object = ctt_fields.GenericForeignKey('objecttype', 'object_id')

    name = models.CharField(max_length=255)
    type = models.CharField(
        help_text="",
        blank=True,
        max_length=40,
    )

    start = models.DateTimeField()
    end = models.DateTimeField()

    @classmethod
    def get_events(cls, obj, filters=None):
        """
        Returns list of all events to given object

        @obj - object
        @filters - dict of ORM filters
        """

        if filters is None:
            filters = {}

        filters.update({
            "object_id": obj.pk,
            "objecttype": ctt_models.ContentType.objects.get_for_model(obj.__class__),
        })

        events = cls.objects.filter(**filters)
        return events

    def as_json(self, follow_fk=True, attachments=False, include_labels=False):
        res = super().as_json(follow_fk, attachments, include_labels)
        res.update({
            "type": self.type,
            "name": self.name,
        })

    def __str__(self):
        return self.name


class ExternalDB(models.Model):
    name = models.CharField(
        max_length=50,
        db_index=True
    )
    label = models.CharField(
        max_length=50
    )
    full_name = models.CharField(
        max_length=150
    )
    unichem_id = models.IntegerField(
        default=None,
        null=True
    )
    ligand_url = models.CharField(
        max_length=255,
        default=None,
        null=True
    )
    target_url = models.CharField(
        max_length=255,
        default=None,
        null=True
    )
    pathway_url = models.CharField(
        max_length=255,
        default=None,
        null=True
    )
    cellline_url = models.CharField(
        max_length=255,
        default=None,
        null=True
    )
    description = models.TextField(
        default=None,
        null=True
    )

    def __str__(self):
        return self.name


class AttributeType(models.Model):
    type = models.TextField(primary_key=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.type


class AttributeManager(models.Manager):

    def get_by_natural_key(self, name):
        return self.get(name=name)


class Attribute(models.Model):

    objects = AttributeManager()

    name = models.TextField(db_index=True)
    description = models.TextField(
        blank=True,
        default=None,
        null=True
    )
    sortable = models.BooleanField(default=False)
    type = models.ForeignKey(
        AttributeType,
        default=5,
        on_delete=models.CASCADE
    )

    class Meta:
        unique_together = ("name", "type")

    def natural_key(self):
        return (self.name, )

    def __str__(self):
        return "{} ({})".format(self.name, self.type)


class AttributeValue(models.Model):
    value = models.TextField(null=True, db_index=True)
    attribute = models.ForeignKey(Attribute, on_delete=models.CASCADE)

    class Meta:
        unique_together = ("value", "attribute")

    def __str__(self):
        return "{} ({})".format(self.value, self.attribute)


class ManufacturerManager(models.Manager):

    def get_by_natural_key(self, abbr):
        return self.get(abbr=abbr)


class Manufacturer(ScreenxModel):
    autocomplete_config = AutocompleteConfig(
        ['abbr', 'name'], order_by='abbr',
        perms='anyone')

    objects = ManufacturerManager()

    abbr = models.CharField(max_length=100, unique=True)

    name = models.CharField(max_length=256)

    def natural_key(self):
        return (self.abbr, )

    def __str__(self):
        return self.name


class UserSetting(ScreenxModel):
    class Meta:
        unique_together = ("key", "user")
    key = models.CharField(max_length=255)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    settings = models.JSONField()


class AddAttributes(abc.ABC):

    @property
    @abc.abstractmethod
    def linker_class(self):
        pass

    @cached_property
    def _source_field(self):
        for f in self.linker_class._meta.fields:
            if all([
                isinstance(f, models.ForeignKey),
                f.related_model not in (AttributeValue, ExternalDB)
            ]):
                return f
        return None

    @cached_property
    def linker_name(self):
        return self._source_field.attname

    @cached_property
    def source_class(self):
        return self._source_field.related_model

    def __init__(self, attr):
        self.attr = attr

    def add(self, id2values):
        # 1. get all values we'll need and add missing to DB
        vals = set()
        for val in id2values.values():
            vals.update(val)
        vals_db = {
            value: pk for value, pk in
            AttributeValue.objects.filter(
                attribute=self.attr, value__in=vals
            ).values_list("value", "pk")
        }

        for value in vals - set(vals_db.keys()):
            new_value = AttributeValue(value=value, attribute=self.attr)
            new_value.save()
            vals_db[value] = new_value.pk

        # 2. get map of attribute values that are already set
        values_set = defaultdict(set)
        LC = self.linker_class
        for obj_id, value in LC.objects.filter(**{
            f"{self.linker_name}__in": id2values.keys()
        }).values_list(self.linker_name, "value__value"):
            values_set[obj_id].add(value)

        # 3. add new values
        batch = []
        for obj_id, vals in id2values.items():
            for new_val in set(vals) - values_set[obj_id]:
                batch.append(LC(**{
                    self.linker_name: obj_id,
                    "value_id": vals_db[new_val]
                }))
        if batch:
            LC.objects.bulk_create(batch)


class Location(ScreenxModel):

    autocomplete_config = AutocompleteConfig(
        ["name"],
        allowed_filters={'bookable'},
        perms="anyone"
    )

    name = models.CharField(max_length=255)

    number = models.CharField(max_length=64, blank=True)

    bookable = models.BooleanField(default=True, blank=True)

    def __str__(self):
        return f"{self.name}{f' ({self.number})' if self.number else ''}"


class ProjectRole(Role):

    class Roles(models.TextChoices):
        supervisor = "supervisor", "Supervisor"
        # screener = "screener", "Screener"
        owner = "owner", "Project owner"
        researcher = "researcher", "Researcher"
        # collaborator = "collaborator", "Collaborator"
        external = "external", "External"
        reader = "reader", "Reader"

    role = models.CharField(max_length=255, choices=Roles.choices)

    project = models.ForeignKey("Project", on_delete=models.CASCADE)


class ProjectStatus(ScreenxModel):
    class Meta(ScreenxModel.Meta):
        verbose_name_plural = "Project statuses"

    autocomplete_config = AutocompleteConfig(["name", "description", "prefix"], perms=["screenx.view_project"])

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class ProjectType(ScreenxModel):
    autocomplete_config = AutocompleteConfig(["name", "description", "prefix"], perms=["screenx.view_project"])

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    prefix = models.CharField(max_length=10)

    def __str__(self):
        return self.name


class FinancingModel(ScreenxModel):
    autocomplete_config = AutocompleteConfig(["name", "description", "prefix"], perms=["screenx.view_project"])

    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    prefix = models.CharField(max_length=10, blank=True)

    def __str__(self):
        return self.name


class ExternalID(ScreenxModel):

    project = models.ForeignKey(
        'Project', on_delete=models.CASCADE,
        null=True
    )
    eid = models.CharField(max_length=255)
    type = models.CharField(max_length=255, blank=True)
    url = models.URLField(blank=True)
    note = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return self.eid


class Fund(ScreenxModel):
    autocomplete_config = AutocompleteConfig(
        ["code", "provider", "programme", "description", "url"],
        perms=["screenx.view_project"]
    )

    code = models.CharField(max_length=255)
    provider = models.CharField(max_length=255, blank=True)
    programme = models.CharField(max_length=255, blank=True)
    description = models.TextField(blank=True)
    start = models.DateField(blank=True, null=True)
    end = models.DateField(blank=True, null=True)
    url = models.URLField(blank=True)

    def __str__(self):
        return self.code


class ProjectManager(models.Manager):

    def with_user(self, user):
        return self.filter(
            projectrole__user_id__in=user,
        )

    def get_queryset(self):
        user = get_current_user()
        res = super().get_queryset()
        if user.is_anonymous:
            return res.filter(access="public")
        if not user.has_perm("screenx.view_all_projects"):
            utgs = user.usertogroup_set.all()
            user_groups = [utg.usergroup for utg in utgs]
            admin_groups = [utg.usergroup for utg in utgs if utg.head]
            res = res.filter(
                models.Q(access="public")
                | (
                    models.Q(projectrole__user_id__in=[user])
                    | models.Q(user_groups__in=admin_groups)
                )
                | models.Q(
                    access="internal",
                    user_groups__in=user_groups
                )
            ).distinct()
        return res


class ProjectToGroup(models.Model):
    class Meta:
        db_table = "screenx_project_user_groups"
        constraints = [
            models.UniqueConstraint(
                name="single_main_project_group",
                fields=("project", "main"),
                condition=models.Q(main=True),
                violation_error_message="Project can have only one main group",
                # deferrable=models.deferrable.DEFERRED
            )
        ]

    project = models.ForeignKey("screenx.Project", on_delete=models.CASCADE)
    usergroup = models.ForeignKey(UserGroup, on_delete=models.CASCADE)
    main = models.BooleanField(default=False)


class Project(Timestamps, ModelTracker, MetadataModel):

    class Meta:
        permissions = [
            ("view_all_projects", "Can view all projects"),
        ]

    autocomplete_config = AutocompleteConfig(
        ['name', 'short_name', 'description'],
        serializer='auto',
        serializer_params={"include": ["children", "roles"]},
        order_by='pk',
        allowed_filters={'project_parent__isnull'},
    )

    objects_all = models.Manager()
    objects = ProjectManager()

    name = models.CharField(
        verbose_name="Name",
        help_text="Name of the project",
        max_length=255,
    )

    short_name = models.CharField(
        verbose_name="Short name",
        help_text="Short name of the project",
        max_length=50,
        blank=True,
        null=True,
        # unique=True
    )

    description = models.TextField(
        verbose_name="Description",
        help_text="Description of the project",
        blank=True,
    )

    project_parent = models.ForeignKey("Project", on_delete=models.SET_NULL, blank=True, null=True)

    status = models.ForeignKey(
        ProjectStatus, on_delete=models.SET_NULL, blank=True, null=True, verbose_name="Status"
    )

    type = models.ForeignKey(
        ProjectType, on_delete=models.SET_NULL, blank=True, null=True, verbose_name="Type"
    )

    # funding = models.TextField(verbose_name="Funding", blank=True)

    funds = models.ManyToManyField(Fund, verbose_name="Funds", blank=True)

    # financing = models.TextField(verbose_name="Financing", blank=True)

    financing_model = models.ForeignKey(
        FinancingModel,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        verbose_name="Financing model"
    )

    class AccessChoices(models.TextChoices):
        public = "public", "Public"
        internal = "internal", "Internal"
        private = "private", "Private"

    access = models.CharField(
        verbose_name="Project access", choices=AccessChoices.choices,
        default=AccessChoices.internal, max_length=64
    )

    user_groups = models.ManyToManyField(UserGroup, through=ProjectToGroup)

    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, default=None,
        verbose_name="Created by"
    )

    # external_ids = models.ManyToManyField(ExternalID, verbose_name="External IDs")

    def __str__(self):
        return self.short_name or self.name

    # @property
    # def detail_url(self):
    #     return reverse(
    #         "projects:detail", kwargs={"pk": self.id}
    #     ) if self.id is not None else reverse("projects:add")

    @property
    def api_url(self):
        return reverse(
            "api:Experiment-detail", kwargs={"pk": self.id}
        ) if apps.is_installed('sxassay') and self.id is not None else None

    def as_json(self, follow_fk=True, attachments=True, include_labels=True):
        res = super().as_json(follow_fk, attachments, include_labels)
        res["experiments"] = []
        res["external_ids"] = []
        res["supervisors"] = []
        res["screeners"] = []
        res["funds"] = []
        # res["attachments"] = [
        #     a.as_json() for a in Attachment.get_attachments(self)
        # ] if attachments else []
        # res["detail_url"] = self.detail_url

        if self.id:
            if follow_fk:
                res["experiments"] = [
                    e.as_json(follow_fk=False) for e in self.experiment_set.all()
                ]
                res["collaborations"] = [
                    role.as_json(follow_fk=False) for role in self.projectrole_set.all()
                ]
                res["external_ids"] = [
                    s.as_json(follow_fk=False) for s in self.externalid_set.all()
                ]
                # res["supervisors"] = [
                #     s.as_json(follow_fk=False) for s in self.supervisors.all()
                # ]
                # res["screeners"] = [
                #     s.as_json(follow_fk=False) for s in self.screeners.all()
                # ]
                res["funds"] = [
                    s.as_json(follow_fk=False) for s in self.funds.all()
                ]

        return res


class ProjectHierarchy(ScreenxModel):
    parent = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="hierarchy_child_set"
    )
    child = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="hierarchy_parent_set"
    )
    name = models.CharField(max_length=255)


class CustomFilter(models.Model):

    class Meta:
        unique_together = ["user", "objecttype", "name"]

    user = models.ForeignKey(User, on_delete=models.CASCADE)

    name = models.CharField(max_length=64)

    objecttype = models.ForeignKey(ctt_models.ContentType, on_delete=models.CASCADE)

    filters = models.JSONField(
        null=True,
        blank=True,
        verbose_name="Filters"
    )

    def as_json(self):
        return {
            "user": self.user.id,
            "name": self.name,
            "objecttype": f"{self.objecttype.app_label}.{self.objecttype.model}",
            "filters": self.filters
        }


class ProjectParameterTypes(ParameterTypeBase):

    usergroup = models.ForeignKey(UserGroup, on_delete=models.CASCADE)

    num = models.IntegerField(blank=True, default=1)

    deleted = models.DateTimeField(blank=True, null=True, default=None)


class ProjectParameter(OntologyParameterBase):

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="parameters")


class Notification(models.Model):

    key = models.CharField(max_length=128)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    enabled = models.BooleanField(default=True)
    type = models.CharField(max_length=64)
