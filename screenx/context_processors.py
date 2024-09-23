import json
from collections import defaultdict
# import abc

# from django.urls import reverse
# from django_utils.urls import user_view_permission
from django.contrib.messages import (
    get_messages, success as msgs, warning as msgw, error as msge, SUCCESS, ERROR, WARNING
)
from django.conf import settings
from .navigation import get_navigation
# from screenx.imports import get_imports


# class NavItem(abc.ABC):

#     @abc.abstractproperty
#     def name(self):
#         pass
#     label = ""
#     icon = ""
#     omit = False
#     other = False
#     tile = True
#     target_blank = False
#     children = []
#     children_split = False

#     def logged(self):
#         return None

#     def __init__(self, req):
#         self.user = req.user
#         self.req = req
#         self.resolver_match = req.resolver_match
#         children = []
#         for ch in self.children:
#             child = ch(req)
#             if child.perm:
#                 children.append(child)
#         self.children = children

#     @property
#     def perm(self):
#         return user_view_permission(self.user, name=self.name)

#     @property
#     def href(self):
#         return reverse(self.name)

#     @property
#     def app_name(self):
#         rm = self.resolver_match
#         app_name = rm.app_name if rm.app_name else None

#         if app_name:
#             app_name = app_name.split(":")[0]
#         return app_name

#     @property
#     def view_name(self):
#         return self.resolver_match.view_name

#     def _is_active(self, name):
#         app = None
#         if ":" in name:
#             app, sname = name.split(":", 1)
#         else:
#             sname = name

#         active = False
#         if app:
#             if app == self.app_name:
#                 active = True
#         elif sname == self.view_name:
#             active = True

#         return active

#     @property
#     def active(self):
#         return self._is_active(self.name)

#     def get_json(self):
#         return {
#             'href': self.href,
#             'target_blank': self.target_blank,
#             'label': self.label,
#             'name': self.name.replace(":", "_"),
#             'active': self.active,
#             'icon': self.icon,
#             'omit': self.omit,
#             'other': self.other,
#             'tile': self.tile,
#             'children': [ch.get_json() for ch in self.children],
#             'childrenSplit': self.children_split,
#         }


# class Projects(NavItem):
#     name = "projects:browse"
#     label = "Projects"
#     icon = "./assets/img/icons/project_icon.svg"


# class Experiments(NavItem):
#     name = "experiments:browse"
#     label = "Experiments"
#     icon = "./assets/img/icons/experiment_icon.svg"


# class SampleSolid(NavItem):
#     name = "samplesolid:browse"
#     label = "Sample solids"
#     icon = "far fa-cube"


# class Library(NavItem):
#     name = "library:browse"
#     label = "Libraries"
#     icon = "fad fa-vials"


# class Source(NavItem):
#     name = "source:browse"
#     label = "Sources"
#     icon = "fad fa-warehouse-alt"


# class Vials(NavItem):
#     name = "platesamples:browse"
#     label = "Vials"
#     icon = "fad fa-flask"


# class Samples(NavItem):
#     name = "samples:browse"
#     label = "Samples"
#     icon = "./assets/img/icons/sample_icon.svg"
#     children_split = True

#     children = [SampleSolid, Library, Source, Vials]


# class Structures(NavItem):
#     name = "structures:browse"
#     label = "Structures"
#     icon = "./assets/img/icons/compound_icon.svg"


# class Reformats(NavItem):
#     name = "plates:reformats:browse"
#     label = "Reformats"
#     icon = "fad fa-th"


# class Plates(NavItem):
#     name = "plates:browse"
#     label = "Plates"
#     icon = "./assets/img/icons/plate_icon.svg"

#     children = [Reformats]
#     children_split = True


# class Admin(NavItem):
#     name = "admin:index"
#     label = "Admin"
#     icon = "fad fa-user-crown"

#     @property
#     def perm(self):
#         return self.user.is_superuser


# class Import(NavItem):
#     name = "import"
#     label = "Import"
#     icon = "fad fa-download fa-rotate-180"
#     omit = True

#     @property
#     def perm(self):
#         for s in get_imports():
#             if not s.permissions or self.user.has_perms(s.permissions):
#                 return True
#         return False


# class Booking(NavItem):

#     @property
#     def name(self):
#         bcals = settings.BOOKING_CALENDARS
#         for name, label in bcals:
#             view_name = f"{name}-calendar"
#             if user_view_permission(self.user, name=view_name):
#                 return view_name
#         return f"{bcals[0][0]}-calendar"

#     @property
#     def active(self):
#         for name, label in settings.BOOKING_CALENDARS:
#             if self._is_active(f"{name}-calendar"):
#                 return True
#         return False

#     label = "Booking"
#     icon = "fad fa-calendar-alt"
#     omit = True


# class Notebook(NavItem):
#     label = "Notebook"
#     name = "notebooks:browse"
#     icon = "fad fa-book"
#     omit = True


# NAVIGATION = [
#     Projects, Experiments, Plates, Samples, Structures, Booking, Notebook, Import, Admin
# ]


# def navigation(req):
#     res = []

#     for Nav in NAVIGATION:
#         nav = Nav(req)
#         if nav.perm:
#             res.append(nav.get_json())

#     return {
#         'navigation_json': json.dumps(res),
#     }

# def navigation(req):
#     return {
#         'navigation_json': json.dumps(get_navigation(req))
#     }


def active_nav_from_url(req):
    active_nav = req.get_full_path().strip("/").split("/")[0]

    return {
        "active_nav": active_nav
    }


def common(req):
    # user = req.user
    messages = defaultdict(list)
    levels = set(['success', 'warning', 'error', 'info'])

    for msg in get_messages(req):
        lt = msg.level_tag
        if lt in levels:
            messages[lt].append(msg.message)

    return {
        "html_head": getattr(settings, "HTML_HEAD", []),
        "site_title": getattr(settings, "SITE_TITLE", ""),
        # 'user_json': json.dumps(
        #     {
        #         "first_name": user.first_name,
        #         "last_name": user.last_name,
        #         "username": user.username,
        #         "pk": user.pk,
        #         "superuser": user.is_superuser,
        #         "user_groups": [g.pk for g in user.user_groups.all()],
        #     } if user and not user.is_anonymous else None
        # ),
        'messages_js': json.dumps(messages),
        "instance_label": settings.INSTANCE_LABEL,
        'printwes_uri': getattr(settings, 'PRINTWES_URI', None),
        'START_YEAR': settings.START_YEAR,
        'CURRENT_YEAR': settings.CURRENT_YEAR
    }
