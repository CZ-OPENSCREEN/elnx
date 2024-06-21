from django.conf import settings

from screenx.navigation import Notebook, Booking, NavItem, Import


class New(NavItem):

    label = "NEW"
    icon = "far fa-plus-square"
    name = "projects:add"


class Doc(NavItem):
    name = "doc"
    label = "Documentation"
    target_blank = True
    href = getattr(settings, "DOCS_URL", None)
    # href = "https://elnx-docs.chembio.cz"
    icon = "far fa-file-alt"
    perm = True


class Support(NavItem):
    name = "support"
    label = "Support"
    target_blank = True
    href = getattr(settings, "SUPPORT_URL", None)
    # href = "***REMOVED***"
    icon = "far fa-headset"
    perm = True


class NotebookProj(Notebook):

    icon = "far fa-book"

    @property
    def active(self):
        return (
            self._is_active(self.name)
            or self._is_active("projects:browse")
            or self._is_active("notebook:browse")
        )


class BookingElnx(Booking):

    icon = "far fa-calendar-alt"


NAVIGATION = [New, NotebookProj, BookingElnx, Import]

for nav in [("DOCS_URL", Doc), ("SUPPORT_URL", Support)]:
    if getattr(settings, nav[0], False):
        NAVIGATION.append(nav[1])
