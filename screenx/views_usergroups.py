import logging
import json

from django.views import View
from django.http import JsonResponse, HttpResponseForbidden

from .models import UserGroup, UserToGroup
from .utils_settings import CustomSettings

logger = logging.getLogger(__name__)

group_settings = CustomSettings()
group_settings.add_section("slack", "Slack notifications")
group_settings.add_setting("slack", "slack_api_token", "API Token", str)


def security(fc):
    def ret(self, req, pk):
        user = req.user
        group = UserGroup.objects.get(pk=pk)
        if UserToGroup.objects.filter(user=user, usergroup=group, head=True).count() == 0:
            return HttpResponseForbidden()
        return fc(self, req, pk, group)
    return ret


class UserGroups(View):

    @security
    def get(self, req, pk, group):
        settings = {}
        gs = group.settings
        if "settings" in gs:
            settings = gs["settings"]

        return JsonResponse({
            # "settings": res
            "settings": group_settings.get_settings(settings, req.user)
        })

    @security
    def post(self, req, pk, group):
        settings = {}
        gs = group.settings
        if gs and "settings" in gs:
            settings = gs["settings"]
        try:
            res = group_settings.set_settings(json.loads(req.POST["value"]), settings, req.user)
            if not group.settings:
                group.settings = {}
            group.settings["settings"] = res
            group.save()

            return JsonResponse({"status": True})
        except Exception as e:
            logger.warning("Failed to set group settings", exc_info=True)
            return JsonResponse({
                "status": False,
                "errors": e.args[0]
            })
