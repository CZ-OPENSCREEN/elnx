import json

from django.urls import reverse
from django_utils.urls import user_view_permission
# from django.conf import settings

NAVIGATION = [
    # ("assays:browse", "Assays", None, ("far", "flask-potion"), False),
    # ("compounds:browse", "Compounds", None, ("far fa-rotate-90", "hexagon"), False),
    # ("targets:browse", "Targets", None, ("far", "dot-circle"), False),
    # (
    #     "upload:upload", "Upload", lambda usr: usr.has_perm("core.add_assay"),
    #     ("far", "upload"), False
    # ),
    # ("login", "Login", False, ("far", "user"), False),
    # ("faq", "Help", None, ("far", "question-circle"), False),
    # ("download", "Download", None, "download", True),
    # ("organizations:organization-list", "Organizations", None, "university", True),
    # ("terms", "Terms", None, "handshake", True),
    # #("https://ecbd.atlassian.net/servicedesk/customer/portal/1", "Feedback", None, ("fa", "envelope"), True),
    # ("ontology:list", "Ontologies", None, "stream", True),
    # # ("taxonomy-view", "Taxonomy", None, None, False),
    # # ("classification:list", "Classification", None, None, False),
    # ("uniprot", "Uniprot", None, ("fad", "dna"), True),
    # ("users:profile", "", True, ("far", "user-circle"), False),
    # ("logout", "", True, ("far", "sign-out"), False),
    # # ("logout", lambda req: f"Logout <span class='user'>({req.user.username})</span>",
    # #     True, ("fad", "sign-out-alt"), False),
    # ("admin:index", "ADMIN", lambda usr: usr.is_superuser or usr.is_staff,
    #     ("fad", "users-cog"), True),
    ("samples:browse", "Samples", None, "fa fa-flask"),
    ("plates:browse", "Plates", None, "fal fa-table"),
    ("admin:index", "_Admin", lambda usr: usr.is_superuser or usr.is_staff,
        "fa fa-users-cog"),
]


# def fluid(req):
#     """Defines the class of the main content element
#         fluid is False = content centered (bootstrap container class)
#         fluid is True (default) = content fills the whole element (bootstrap container-fluid class)
#     """

#     # rm = req.resolver_match
#     # view_name = rm.view_name
#     # app_name = rm.app_name if rm.app_name else None
#     res = {}

#     # if app_name in ["users", "organizations"] or "password" in view_name:
#     #     res["fluid"] = True

#     return res


def navigation(req):
    res = []

    rm = req.resolver_match
    view_name = rm.view_name
    app_name = rm.app_name if rm.app_name else None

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

    return {
        # "TEST": getattr(settings, "TEST", False),
        # "TEST_LABEL": getattr(settings, "TEST_LABEL", "TEST"),
        'user_json': json.dumps(
            {
                "first_name": user.first_name,
                "last_name": user.last_name,
                "username": user.username,
            } if user and not user.is_anonymous else None
        ),
        'navigation_json': json.dumps(res),
    }
