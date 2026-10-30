import abc

from django import forms
from django.contrib.contenttypes.models import ContentType
from django.contrib.messages import get_messages

from screenx.base import EditViewBase

from django.core.exceptions import PermissionDenied

from .api.serializers import MetadataTemplateSerializer
from .models import MetadataTemplate  # , Metadata, MetadataBase


class MetadataEditBase(abc.ABC):

    def get_metadata_templates(self, model=None):
        '''
        Return a list of metadata templates.
        Used mainly in init data like res["metadata_templates"] = self.get_metadata_templates()
        :return:
        '''
        model = model if model else self.model
        templates = (
            MetadataTemplate(name="General metadata", id=0),
            *MetadataTemplate.objects.filter(objecttype=ContentType.objects.get_for_model(model))
        )
        result = MetadataTemplateSerializer(templates, many=True).data
        return result

    def _process_metadata(self, obj, metadata):
        pass
    #     '''
    #     Should be used in form_valid() method to process the metadata to index table after saving object obj
    #
    #     :param obj:
    #     :return:
    #     '''
    #     if metadata:
    #         content_type = ContentType.objects.get_for_model(obj)
    #         Metadata.objects.filter(objecttype=content_type, object_id=obj.pk).delete()
    #         metadata = []
    #         for group in obj.metadata.values():
    #             group_name = group["name"]
    #             for field in group["data"]:
    #                 if field["name"]["value"] and type(field["name"]["value"]) == list:
    #                     name = field["name"]["value"][0].get("label")
    #                 else:
    #                     name = field["name"]["value"]
    #                 if field["type"] in (MetadataBase.Types.link.label):
    #                     continue
    #                 elif field["type"] == MetadataBase.Types.sxobject.label:
    #                     value = field["value"]["value"]
    #                     label = value["label"]
    #                     try:
    #                         source = value["contentType"]["model"]
    #                     except (TypeError, KeyError):
    #                         source = None
    #                     v = value["pk"]
    #                     metadata.append(
    #                         Metadata(
    #                             group=group_name,
    #                             key_label=name,
    #                             type=field["type"],
    #                             value=v,
    #                             label=label,
    #                             source=source,
    #                             objecttype=content_type,
    #                             object_id=obj.pk)
    #                     )
    #                 elif isinstance(field["value"]["value"], list):
    #                     for value in field["value"]["value"]:
    #                         label = value["label"]
    #                         source = value.get("ontology")
    #                         value = value["value"]
    #                         metadata.append(
    #                             Metadata(
    #                                 group=group_name,
    #                                 key_label=name,
    #                                 type=field["type"],
    #                                 value=value,
    #                                 label=label,
    #                                 source=source,
    #                                 objecttype=content_type,
    #                                 object_id=obj.pk)
    #                         )
    #                 elif field["value"]["value"]:
    #                     value = field["value"]["value"]
    #                     label = field["value"].get("label", field["value"]["value"])
    #                     source = field["value"].get("ontology")
    #                     metadata.append(
    #                         Metadata(
    #                             group=group_name,
    #                             key_label=name,
    #                             type=field["type"],
    #                             value=value,
    #                             label=label,
    #                             source=source,
    #                             objecttype=content_type,
    #                             object_id=obj.pk
    #                         )
    #                     )
    #         obj.save()
    #         Metadata.objects.bulk_create(metadata)


class TemplateForm(forms.ModelForm):
    class Meta:
        model = MetadataTemplate
        fields = ["name", "data", "user_groups", "public", "mandatory", "objecttype"]
        # exclude = ["created", "modified", "user"]

    def __init__(self, *args, objecttype=None, **kwargs):
        super().__init__(*args, **kwargs)
        # user = get_current_user()
        otq = ContentType.objects.filter(app_label="sxnotebook", model="recordversion")
        # if objecttype:
        #     try:
        #         app, name = objecttype.split(".")
        #         otq = otq.filter(app_label=app, model=name)
        #     except Exception as e:
        #         return HttpResponseBadRequest(f"Unknown object type {objecttype}")
        # if not otq:
        #     otq = ContentType.objects.filter(
        #         templateablecontenttype__user_groups__in=user.user_groups.all()
        #     )
        self.fields['objecttype'].queryset = otq
        self.fields['objecttype'].empty_label = None
        #self.fields['objecttype'].label_from_instance = lambda ct: (
        #    f"{ct.model.title()} ({apps.get_app_config(ct.app_label).verbose_name})"
        #)  # TODO this is not compatible with output of ObjectTypeSerializer


class TemplateEdit(EditViewBase):
    model = MetadataTemplate
    app_namespace = "templates"
    template_component = True
    component = "sxmetadata/editTemplate/EditTemplate"
    wide_edit = True

    form = TemplateForm

    def _get_objecttype(self):
        return getattr(self.request, "GET" if self.request.method == "GET" else "POST").get(
            "objecttype_set"
        )

    def get_form_instance(self, data=None):
        ot = self._get_objecttype()
        params = {}
        if ot:
            params["objecttype"] = ot
        self.form_instance = self.form(
            data, instance=self.object, initial=self.form_initial,
            prefix=self.form_prefix, **params
        )

    def init_data(self):
        ret = super().init_data()
        ot = self._get_objecttype()
        if ot:
            ret["objectType"] = ot
        return ret

    @property
    def form_initial(self):
        if not self.object:
            # prefill user groups of the current user for new templates
            return {
                "user_groups": list(
                    self.request.user.user_groups.values_list("pk", flat=True)
                )
            }
        return None

    def check_permission(self, pk):
        perm = self.perm_name("change" if pk else "add")
        if not self.request.user.has_perm(perm):
            raise PermissionDenied()

    def validate_form(self, form):
        ret = form.is_valid()
        if not hasattr(form.instance, "user"):
            form.instance.user = self.request.user
        return ret
        # if form.instance.user == self.request.user:
        #     return ret
        # else:
        #     # form.errors.get("user", [])
        #     # return False
        #     raise PermissionDenied()

    def post_success_return(self):
        messages_list = [
            {"text": str(m), "level": m.level_tag}
            for m in get_messages(self.request)
        ]
        response = super().post_success_return()
        response["messages"] = messages_list
        return response
