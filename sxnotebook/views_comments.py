import json

from django.views import View
from django.http import JsonResponse

from .models import Comment, Record, RecordVersion
from .api.serializers import CommentSerializer

CSI = ["user", "replies"]


class CommentView(View):
    def get(self, req, recid=None):
        parent = req.GET.get("parent")
        params = {}
        params["parent_id"] = parent or None
        comments = Comment.objects.filter(
            record_id=recid,
            parent_id=parent or None,
        ).order_by("created")

        return JsonResponse({
            "comments": CommentSerializer(comments, include=CSI, many=True).data
        })

    def post(self, req, recid=None):
        rec = Record.objects.get(pk=recid)
        rev = RecordVersion.objects.get(record=rec, latest=True)
        comment = Comment(
            record=rec,
            version=rev,
            user=req.user,
            text=req.POST["text"],
            parent_id=req.POST.get("parent") or None,
        )
        comment.save()
        return JsonResponse({
            "comment": CommentSerializer(comment, include=CSI).data
        })

    def put(self, req, recid=None):
        data = json.loads(req.body)
        comment = Comment.objects.get(pk=recid)
        comment.text = data["text"]
        comment.save()

        return JsonResponse({
            "comment": CommentSerializer(comment, include=CSI).data
        })
