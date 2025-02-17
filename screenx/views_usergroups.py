import json

from django.views import View
from django.http import JsonResponse, HttpResponseNotAllowed

from .models import UserGroup, UserToGroup


GROUP_SETTINGS_SECTIONS = {
    "slack": "Slack notifications"
}


GROUP_SETTINGS = {
    "slack": [
        {
            "name": "slack_api_token",
            "label": "API Token",
            "default": "",
            "type": str,
        }
    ]
}


def add_section(name, label):
    if name not in GROUP_SETTINGS:
        GROUP_SETTINGS_SECTIONS[name] = label
        GROUP_SETTINGS[name] = []


def add_setting(section, name, label, type, default=None):
    if section in GROUP_SETTINGS_SECTIONS:
        GROUP_SETTINGS[section].append({
            "name": name,
            "label": label,
            "type": type,
            "default": default,
        })


def security(fc):
    def ret(self, req, pk):
        user = req.user
        group = UserGroup.objects.get(pk=pk)
        if UserToGroup.objects.filter(user=user, usergroup=group, head=True).count() == 0:
            return HttpResponseNotAllowed()
        return fc(self, req, pk, group)
    return ret


class UserGroups(View):

    @security
    def get(self, req, pk, group):
        # user = req.user
        # group = UserGroup.objects.get(pk=pk)
        # if UserToGroup.objects.filter(user=user, usergroup=group, head=True).count() == 0:
        #     return HttpResponseNotAllowed()
        settings = {}
        gs = group.settings
        if "settings" in gs:
            settings = gs["settings"]

        res = {}
        for name, label in GROUP_SETTINGS_SECTIONS.items():
            res[name] = {
                "label": label,
                "items": []
            }

        for grp, items in GROUP_SETTINGS.items():
            for item in items:
                name = item["name"]
                if name in settings:
                    val = settings[name]
                else:
                    val = item["default"] if item["default"] is not None else item["type"]()
                res[grp]["items"].append({
                    "name": name,
                    "label": item["label"],
                    "value": val,
                    "type": item["type"].__name__
                })

        return JsonResponse({
            "settings": res
        })

    @security
    def post(self, req, pk, group):
        key2item = {}
        errors = {}
        settings = {}
        gs = group.settings
        if gs and "settings" in gs:
            settings = gs["settings"]
        for items in GROUP_SETTINGS.values():
            for item in items:
                key2item[item["name"]] = item
        for k, v in json.loads(req.POST["value"]).items():
            item = key2item.get(k)
            if not item:
                continue
            try:
                v = item["type"](v)
            except (ValueError, TypeError):
                errors[item["name"]] = "Invalid value"
            settings[k] = v
        if errors:
            return JsonResponse({
                "status": False,
                "errors": errors
            })
        # gs["settings"] = settings
        if not group.settings:
            group.settings = {}
        group.settings["settings"] = settings
        group.save()

        return JsonResponse({"status": True})
