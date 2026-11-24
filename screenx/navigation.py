import abc
import logging
from typing import Annotated

from django.urls import reverse, NoReverseMatch
from screenx.utils.urls import user_view_permission
from django.conf import settings
from django.utils.module_loading import import_string

from screenx.imports import get_imports

logger = logging.getLogger(__name__)


class NavItem(abc.ABC):
    @property
    @abc.abstractmethod
    def name(self) -> str:
        pass

    label: str = ""
    icon: str | tuple[Annotated[str, "module name"], Annotated[str, "icon name"]] = ""
    tooltip: str = ""
    omit: bool = False
    primary: bool = False
    other: bool = False
    tile: bool = True
    target_blank: bool = False
    children: list = []
    children_split: bool = False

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
        try:
            return user_view_permission(self.user, name=self.name)
        except NoReverseMatch:
            return False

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
        chs = []
        for ch in self.children:
            try:
                chs.append(ch.get_json())
            except NoReverseMatch:
                pass
        return {
            'href': self.href,
            'target_blank': self.target_blank,
            'label': self.label,
            'name': self.name.replace(":", "_"),
            'tooltip': self.tooltip,
            'active': self.active,
            'icon': self.icon,
            'omit': self.omit,
            'primary': self.primary,
            'other': self.other,
            'tile': self.tile,
            'children': chs,
            'childrenSplit': self.children_split,
        }


class Projects(NavItem):
    name = "projects:browse"
    label = "Projects"
    icon = ("core", "project_icon")


class Experiments(NavItem):
    name = "experiments:browse"
    label = "Experiments"
    icon = ("core", "experiment_icon")


class SampleSolid(NavItem):
    name = "samplesolid:browse"
    label = "Sample solids"
    icon = "sym_o_deployed_code"


class Library(NavItem):
    name = "library:browse"
    label = "Libraries"
    icon = "sym_o_lab_panel"


class Source(NavItem):
    name = "source:browse"
    label = "Sources"
    icon = "sym_o_warehouse"


class Vials(NavItem):
    name = "platesamples:browse"
    label = "Vials"
    icon = "sym_o_science"


class Samples(NavItem):
    name = "samples:browse"
    label = "Samples"
    icon = ("core", "sample_icon")
    children_split = True

    children = [SampleSolid, Library, Source, Vials]


class Structures(NavItem):
    name = "structures:browse"
    label = "Structures"
    icon = ("core", "compound_icon")


class Reformats(NavItem):
    name = "plates:reformats:browse"
    label = "Reformats"
    icon = "sym_o_grid_on"


class Assayplates(NavItem):
    name = "assayplates:browse"
    label = "Assay Plates"
    icon = "sym_o_colorize"

    @property
    def perm(self):
        return self.user.has_perm("sxcm.view_plate")


class Plates(NavItem):
    name = "plates:browse"
    label = "Plates"
    icon = ("core", "plate_icon")

    children = [Reformats, Assayplates]
    children_split = True


class Admin(NavItem):
    name = "admin:index"
    label = "Admin"
    icon = ("core", "admin_icon")

    @property
    def perm(self):
        return self.user.is_superuser


class Import(NavItem):
    name = "import"
    label = "Import"
    icon = ("core", "import_icon")
    omit = True

    @property
    def perm(self):
        if not self.user.is_authenticated:
            return False

        return any(not s.permissions or self.user.has_perms(s.permissions) for s in get_imports())


class Booking(NavItem):

    @property
    def name(self):
        bcals = settings.BOOKING_CALENDARS
        for name, _label in bcals:
            view_name = f"{name}-calendar"
            if user_view_permission(self.user, name=view_name):
                return view_name
        return f"{bcals[0][0]}-calendar"

    @property
    def active(self):
        return any(self._is_active(f"{name}-calendar") for name, _label in settings.BOOKING_CALENDARS)

    label = "Booking"
    icon = ("core", "booking_icon")
    omit = True


class Notebook(NavItem):
    label = "Notebook"
    name = "notebooks:browse"
    icon = ("core", "notebook_icon")
    omit = True


class MetadataTemplates(NavItem):
    name = "templates:browse"
    label = "Metadata Templates"
    icon = ("core", "metadata_icon")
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
