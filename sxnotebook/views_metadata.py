import json

from django.views import View
from django.http import JsonResponse
from django.db.models import Q

from screenx.models import UserGroup

from .models import MetadataTemplate


class MetadataTemplateView(View):

    def get(self, req):
        res = []
        user = req.user

        objs = MetadataTemplate.objects.filter(
            Q(user=user) | Q(user_groups__in=user.user_groups.all())
            | Q(public=True)
        )

        for pk, name in objs.values_list("pk", "name"):
            res.append({
                "pk": pk, "name": name
            })

        return JsonResponse({
            "results": res
        })

    def post(self, req):
        d = json.loads(req.body)
        template = MetadataTemplate(
            name=d["name"],
            data=d["data"],
            user=req.user,
            public=d.get("public", False),
        )
        template.save()

        if d.get("usergroups"):
            ugs = UserGroup.objects.filter(pk__in=d["usergroups"])
            template.user_groups.set(ugs)

        return JsonResponse({
            "status": True
        })

    def put(self, req, pk):
        obj = MetadataTemplate.objects.get(pk=pk)
        d = json.loads(req.body)
        obj.name = d.get("name")
        obj.data = d.get("data")
        obj.public = bool(int(d.get("public")))

        return JsonResponse({
            "status": True
        })

    def delete(self, req, pk):
        MetadataTemplate.objects.get(pk=pk).delete()
        return JsonResponse({
            "status": True
        })
