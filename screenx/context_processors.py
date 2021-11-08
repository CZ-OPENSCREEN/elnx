import json
from collections import defaultdict

from django.urls import reverse
from django_utils.urls import user_view_permission
from django.contrib.messages import (
    get_messages, success as msgs, warning as msgw, error as msge, SUCCESS, ERROR, WARNING
)
# from django.conf import settings

NAVIGATION = [
    ("projects:browse", "Projects", None, "./assets/img/icons/project_icon.svg"),
    ("experiments:browse", "Experiments", None, "./assets/img/icons/experiment_icon.svg"),
    ("samples:browse", "Samples", None, "./assets/img/icons/sample_icon.svg"),
    ("structures:browse", "Structures", None, "./assets/img/icons/compound_icon.svg"),
    ("plates:browse", "Plates", None, "./assets/img/icons/plate_icon.svg"),
    ("admin:index", "Admin", lambda usr: usr.is_superuser or usr.is_staff,
        "./assets/img/icons/admin_icon.svg"),
]


def navigation(req):
    res = []

    rm = req.resolver_match
    view_name = rm.view_name
    app_name = rm.app_name if rm.app_name else None
    
    if app_name:
        app_name = app_name.split(":")[0]

    for name, label, logged, icon in NAVIGATION:
        lfc = None
        if callable(logged):
            lfc = logged(req.user)
        if lfc if (lfc is not None) else (logged is None or logged == req.user.is_authenticated):
            if not user_view_permission(req.user, name=name):
                continue
            app = None
            href = reverse(name)
            if ":" in name:
                app, sname = name.split(":")
            else:
                sname = name

            active = False
            if app:
                if app == app_name:
                    active = True
            elif sname == view_name:
                active = True

            # if isinstance(icon, tuple):
            #     icon_namespace, icon = icon
            # else:
            #     icon_namespace = "fa"

            nav_item = {
                'href': href,
                # 'button_id': f"{label.lower()}_button",
                'label': label(req).upper() if callable(label) else label,
                'name': name.replace(":", "_"),
                'active': active,
                'icon': icon,
                # 'icon_namespace': icon_namespace,
                'icon_only': False,
            }
            
            label = nav_item["label"]
            if label is not None:
                label = label.upper()
                if label.startswith("_"):
                    label = label[1:]
                    nav_item["icon_only"] = True

                nav_item["label"] = label

            res.append(nav_item)

    user = req.user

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
