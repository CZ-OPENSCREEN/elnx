from collections import defaultdict

from .models import Notification


class CustomSettingsBase(object):

    def __init__(self):
        self.sections = {}
        self.settings = {}

    def add_section(self, name, label):
        if name not in self.settings:
            self.sections[name] = label
            self.settings[name] = []


class CustomSettings(CustomSettingsBase):

    def add_setting(self, section, name, label, type, default=None, choices=None, props=None):
        if section in self.sections:
            self.settings[section].append({
                "name": name,
                "label": label,
                "type": type,
                "default": default,
                "choices": choices,
                "props": props or {},
            })

    def add_dynamic_setting(self, section, fc):
        if section in self.sections:
            self.settings[section].append(fc)

    def get_settings(self, settings, user, cast_type=True):
        res = {}
        for name, label in self.sections.items():
            res[name] = {
                "label": label,
                "items": []
            }

        for grp, items in self.settings.items():
            ips = []
            for item in items:
                if callable(item):
                    ic = item(user)
                    if isinstance(ic, list):
                        ips.extend(ic)
                    else:
                        ips.append(ic)
                else:
                    ips.append(item)
            for item in ips:
                if callable(item):
                    res[grp]["items"].append(item(settings))
                else:
                    name = item["name"]
                    if name in settings:
                        val = settings[name]
                    else:
                        val = item["default"] if item["default"] is not None else item["type"]()
                    res[grp]["items"].append({
                        "name": name,
                        "label": item["label"],
                        "value": val,
                        "type": item["type"].__name__ if cast_type else item["type"],
                        "choices": item.get("choices"),
                        "props": item.get("props") or {},
                    })
        return res

    def set_settings(self, new_settings, current_settings, user):
        key2item = {}
        errors = {}
        settings = {}
        cs = current_settings or {}
        if cs and "settings" in cs:
            settings = cs["settings"]

        for vals in self.get_settings({}, user, False).values():
            for i in vals["items"]:
                key2item[i["name"]] = i
        # for items in self.settings.values():
        #     for item in items:
        #         key2item[item["name"]] = item
        for k, v in new_settings.items():
            item = key2item.get(k)
            if not item:
                continue
            try:
                v = item["type"](v)
            except (ValueError, TypeError):
                errors[item["name"]] = "Invalid value"
            settings[k] = v
        if errors:
            raise Exception(errors)
        # gs["settings"] = settings
        return settings
        # if not group.settings:
        #     group.settings = {}
        # group.settings["settings"] = settings
        # group.save()

        # return JsonResponse({"status": True})


class NotificationSettings(CustomSettingsBase):

    def add_setting(self, section, name, label):
        if section in self.sections:
            self.settings[section].append({
                "name": name,
                "label": label,
            })

    def get_settings(self, user):
        channels = {"email": True}
        for ug in user.user_groups.all():
            if ug.get_settings("slack_api_token"):
                channels["slack"] = False
                break

        cn = defaultdict(lambda: {**channels})
        for k, e, t in Notification.objects.filter(user=user).values_list(
            "key", "enabled", "type"
        ):
            if t in cn[k]:
                cn[k][t] = e

        res = {}
        for k, v in self.settings.items():
            res[k] = {
                "label": self.sections[k],
                "items": []
            }
            for i in v:
                res[k]["items"].append({
                    "name": i["name"],
                    "label": i["label"],
                    "value": cn[i["name"]]
                })
        return res


GROUP_SETTINGS = {}


def register_group_settings(name, label, icon, app, component):
    if name not in GROUP_SETTINGS:
        GROUP_SETTINGS[name] = {
            "label": label,
            "icon": icon,
            "app": app,
            "component": component,
        }
