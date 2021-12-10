import json
from collections import defaultdict
import abc

from django.urls import reverse
from django_utils.urls import user_view_permission
from django.contrib.messages import (
    get_messages, success as msgs, warning as msgw, error as msge, SUCCESS, ERROR, WARNING
)
# from django.conf import settings


class NavItem(abc.ABC):

    @abc.abstractproperty
    def name(self):
        pass
    label = ""
    icon = ""
    omit = False

    def logged(self):
        return None

    def __init__(self, req):
        self.user = req.user
        self.req = req
        self.resolver_match = req.resolver_match

    @property
    def perm(self):
        return user_view_permission(self.user, name=self.name)

    @property
    def href(self):
        return reverse(self.name)

    @property
    def app_name(self):
        rm = self.resolver_match
        app_name = rm.app_name if rm.app_name else None

        if app_name:
            app_name = app_name.split(":")[0]
        return app_name

    @property
    def view_name(self):
        return self.resolver_match.view_name

    @property
    def active(self):
        app = None
        if ":" in self.name:
            app, sname = self.name.split(":")
        else:
            sname = self.name

        active = False
        if app:
            if app == self.app_name:
                active = True
        elif sname == self.view_name:
            active = True

        print(app, sname, self.app_name, self.view_name)
        return active

    def get_json(self):
        return {
            'href': self.href,
            'label': self.label,
            'name': self.name.replace(":", "_"),
            'active': self.active,
            'icon': self.icon,
            'omit': self.omit
        }


class Projects(NavItem):
    name = "projects:browse"
    label = "Projects"
    icon = "./assets/img/icons/project_icon.svg"


class Experiments(NavItem):
    name = "experiments:browse"
    label = "Experiments"
    icon = "./assets/img/icons/experiment_icon.svg"


class Samples(NavItem):
    name = "samples:browse"
    label = "Samples"
    icon = "./assets/img/icons/sample_icon.svg"


class Structures(NavItem):
    name = "structures:browse"
    label = "Structures"
    icon = "./assets/img/icons/compound_icon.svg"


class Plates(NavItem):
    name = "plates:browse"
    label = "Plates"
    icon = "./assets/img/icons/plate_icon.svg"


class Admin(NavItem):
    name = "admin:index"
    label = "Admin"
    icon = "fad fa-user-crown"

    def logged(self):
        return self.user.is_superuser


class Import(NavItem):
    name = "import"
    label = "Import"
    icon = "fad fa-upload"
    omit = True


NAVIGATION = [
    Projects, Experiments, Plates, Samples, Structures, Admin, Import
    # ("projects:browse", "Projects", None, "./assets/img/icons/project_icon.svg"),
    # ("experiments:browse", "Experiments", None, "./assets/img/icons/experiment_icon.svg"),
    # ("samples:browse", "Samples", None, "./assets/img/icons/sample_icon.svg"),
    # ("structures:browse", "Structures", None, "./assets/img/icons/compound_icon.svg"),
    # ("plates:browse", "Plates", None, "./assets/img/icons/plate_icon.svg"),
    # (
    #     "admin:index", "Admin", lambda usr: usr.is_superuser or usr.is_staff,
    #     "./assets/img/icons/admin_icon.svg"
    # ),
    # ("import"),
]


def navigation(req):
    res = []

    for Nav in NAVIGATION:
        nav = Nav(req)
        if nav.perm:
            res.append(nav.get_json())

    # rm = req.resolver_match
    # view_name = rm.view_name
    # app_name = rm.app_name if rm.app_name else None

    # if app_name:
    #     app_name = app_name.split(":")[0]

    # for name, label, logged, icon in NAVIGATION:
    #     lfc = None
    #     if callable(logged):
    #         lfc = logged(req.user)
    #     if lfc if (lfc is not None) else (logged is None or logged == req.user.is_authenticated):
    #         if not user_view_permission(req.user, name=name):
    #             continue
    #         app = None
    #         href = reverse(name)
    #         if ":" in name:
    #             app, sname = name.split(":")
    #         else:
    #             sname = name

    #         active = False
    #         if app:
    #             if app == app_name:
    #                 active = True
    #         elif sname == view_name:
    #             active = True

    #         # if isinstance(icon, tuple):
    #         #     icon_namespace, icon = icon
    #         # else:
    #         #     icon_namespace = "fa"

    #         nav_item = {
    #             'href': href,
    #             # 'button_id': f"{label.lower()}_button",
    #             'label': label(req).upper() if callable(label) else label,
    #             'name': name.replace(":", "_"),
    #             'active': active,
    #             'icon': icon,
    #             # 'icon_namespace': icon_namespace,
    #             'icon_only': False,
    #         }

    #         label = nav_item["label"]
    #         if label is not None:
    #             label = label.upper()
    #             if label.startswith("_"):
    #                 label = label[1:]
    #                 nav_item["icon_only"] = True

    #             nav_item["label"] = label

    #         res.append(nav_item)

    user = req.user

    # if user_view_permission(user, name="import"):
    #     res.append({
    #         'href': reverse("import"),
    #         'label': 'Import',
    #         'name': 'import'
    #     })

    messages = defaultdict(list)
    levels = set(['success', 'warning', 'error'])

    for msg in get_messages(req):
        lt = msg.level_tag
        if lt in levels:
            messages[lt].append(msg.message)

    return {
        'user_json': json.dumps(
            {
                "first_name": user.first_name,
                "last_name": user.last_name,
                "username": user.username,
            } if user and not user.is_anonymous else None
        ),
        'navigation_json': json.dumps(res),
        'messages_js': json.dumps(messages),
    }
