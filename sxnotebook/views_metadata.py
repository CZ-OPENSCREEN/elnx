import json

from django.views import View
from django.http import JsonResponse, Http404
from django.db.models import Q
from django.core.exceptions import PermissionDenied

from screenx.models import UserGroup

from .models import MetadataTemplate


class MetadataTemplateView(View):

    @property
    def queryset(self):
        user = self.request.user
        return MetadataTemplate.objects.filter(
            Q(user=user) | Q(user_groups__in=user.user_groups.all())
            | Q(public=True)
        ).distinct()

    def get(self, req, pk=None):
        res = []
        # user = req.user

        # objs = MetadataTemplate.objects.filter(
        #     Q(user=user) | Q(user_groups__in=user.user_groups.all())
        #     | Q(public=True)
        # )

        if pk:
            try:
                obj = self.queryset.get(pk=pk)
                return JsonResponse({
                    "result": {
                        "name": obj.name,
                        "data": obj.data,
                        "user": obj.user_id,
                        "pk": obj.pk,
                        "public": obj.public,
                        "user_groups": list(obj.user_groups.all().values_list("pk", flat=True)),
                    }
                })
            except MetadataTemplate.DoesNotExist:
                raise Http404()

        for r in self.queryset.only(
            "pk", "name", "user_id", "public"
        ).prefetch_related("user_groups"):
            res.append({
                "pk": r.pk, "name": r.name, "user": r.user_id, "public": r.public,
                "user_groups": [g.pk for g in r.user_groups.all()],
            })

        return JsonResponse({
            "results": res
        })

    def save(self, obj):
        d = json.loads(self.request.body)
        obj.name = d.get("name")
        obj.data = d.get("data")
        obj.public = d.get("public")
        obj.save()

        ugs = []
        if d.get("usergroups"):
            ugs = UserGroup.objects.filter(pk__in=d["usergroups"])
        obj.user_groups.set(ugs)
        return obj

    def post(self, req):
        self.save(MetadataTemplate(user=req.user))

        return JsonResponse({
            "status": True
        })

    def put(self, req, pk):
        try:
            obj = self.queryset.get(pk=pk)
            if obj.user != req.user:
                raise PermissionDenied()
            self.save(obj)
        except MetadataTemplate.DoesNotExist:
            raise Http404()

        return JsonResponse({
            "status": True
        })

    def delete(self, req, pk):
        try:
            self.queryset.get(pk=pk).delete()
            return JsonResponse({
                "status": True
            })
        except MetadataTemplate.DoesNotExist:
            raise Http404()
