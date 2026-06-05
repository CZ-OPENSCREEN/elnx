import abc
import logging

from django.urls import reverse
from django_utils.urls import user_view_permission
from django.conf import settings
from django.urls.base import NoReverseMatch
from django.utils.module_loading import import_string

from screenx.imports import get_imports

logger = logging.getLogger(__name__)


class NavItem(abc.ABC):
    @property
    @abc.abstractmethod
    def name(self) -> str:
        pass

    label = ""
    icon = ""
    omit = False
    other = False
    tile = True
    target_blank = False
    children = []
    children_split = False

    def logged(self):
        return None

    def __init__(self, req):
        self.user = req.user
        self.req = req
        self.resolver_match = req.resolver_match
        children = []
        for ch in self.children:
            child = ch(req)
            if child.perm:
                children.append(child)
        self.children = children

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

    def _is_active(self, name):
        app = None
        if ":" in name:
            app, sname = name.split(":", 1)
        else:
            sname = name

        active = False
        if app:
            if app == self.app_name:
                active = True
        elif sname == self.view_name:
            active = True

        return active

    @property
    def active(self):
        return self._is_active(self.name)

    def get_json(self):
        return {
            'href': self.href,
            'target_blank': self.target_blank,
            'label': self.label,
            'name': self.name.replace(":", "_"),
            'active': self.active,
            'icon': self.icon,
            'omit': self.omit,
            'other': self.other,
            'tile': self.tile,
            'children': [ch.get_json() for ch in self.children],
            'childrenSplit': self.children_split,
        }


class Projects(NavItem):
    name = "projects:browse"
    label = "Projects"
    icon = "./assets/img/icons/project_icon.svg"


class Experiments(NavItem):
    name = "experiments:browse"
    label = "Experiments"
    icon = "./assets/img/icons/experiment_icon.svg"


class SampleSolid(NavItem):
    name = "samplesolid:browse"
    label = "Sample solids"
    icon = "far fa-cube"


class Library(NavItem):
    name = "library:browse"
    label = "Libraries"
    icon = "fad fa-vials"


class Source(NavItem):
    name = "source:browse"
    label = "Sources"
    icon = "fad fa-warehouse-alt"


class Vials(NavItem):
    name = "platesamples:browse"
    label = "Vials"
    icon = "fad fa-flask"


class Samples(NavItem):
    name = "samples:browse"
    label = "Samples"
    icon = "./assets/img/icons/sample_icon.svg"
    children_split = True

    children = [SampleSolid, Library, Source, Vials]


class Structures(NavItem):
    name = "structures:browse"
    label = "Structures"
    icon = "./assets/img/icons/compound_icon.svg"


class Reformats(NavItem):
    name = "plates:reformats:browse"
    label = "Reformats"
    icon = "fad fa-th"


class Assayplates(NavItem):
    name = "assayplates:browse"
    label = "Assay Plates"
    icon = "fad fa-eye-dropper"

    @property
    def perm(self):
        return self.user.has_perm("sxcm.view_plate")


class Plates(NavItem):
    name = "plates:browse"
    label = "Plates"
    icon = "./assets/img/icons/plate_icon.svg"

    children = [Reformats, Assayplates]
    children_split = True


class Admin(NavItem):
    name = "admin:index"
    label = "Admin"
    icon = "fad fa-user-crown"

    @property
    def perm(self):
        return self.user.is_superuser


class Import(NavItem):
    name = "import"
    label = "Import"
    icon = "fad fa-download fa-rotate-180"
    omit = True

    @property
    def perm(self):
        if not self.user.is_authenticated:
            return False
        for s in get_imports():
            if not s.permissions or self.user.has_perms(s.permissions):
                return True
        return False


class Booking(NavItem):

    @property
    def name(self):
        bcals = settings.BOOKING_CALENDARS
        for name, label in bcals:
            view_name = f"{name}-calendar"
            if user_view_permission(self.user, name=view_name):
                return view_name
        return f"{bcals[0][0]}-calendar"

    @property
    def active(self):
        for name, label in settings.BOOKING_CALENDARS:
            if self._is_active(f"{name}-calendar"):
                return True
        return False

    label = "Booking"
    icon = "fad fa-calendar-alt"
    omit = True


class Notebook(NavItem):
    label = "Notebook"
    name = "notebooks:browse"
    icon = "fad fa-book"
    omit = True


class MetadataTemplates(NavItem):
    name = "templates:browse"
    label = "Metadata Templates"
    icon = "fad fa-clipboard-list"
    omit = True


NAVIGATION_DEFAULT = [
    Projects, Experiments, Plates, Samples, Structures, Booking,
    Notebook, MetadataTemplates, Import, Admin
]


def register_navigation(cls):
    nav = import_string(settings.NAVIGATION)
    nav.append(cls)


def get_navigation(req, navigation=None):
    res = []
    try:
        nav = import_string(settings.NAVIGATION)
    except ImportError:
        logger.warning("Navigation import error", exc_info=True)
        nav = []
    # for Nav in NAVIGATION_DEFAULT if navigation is None else navigation:
    for Nav in navigation or nav:
        nav = Nav(req)
        try:
            if nav.perm:
                res.append(nav.get_json())
        except NoReverseMatch:
            pass
    return res
    # return {
    #     'navigation_json': json.dumps(res),
    # }
