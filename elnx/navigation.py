from django.conf import settings

from screenx.navigation import Notebook, Booking, NavItem, Import


class New(NavItem):

    label = "NEW"
    icon = "sym_o_add_box"
    name = "projects:add"
    primary = True
    tooltip = "Add new notebook project"


class Doc(NavItem):
    name = "doc"
    label = "Documentation"
    target_blank = True
    href = getattr(settings, "DOCS_URL", None)
    # href = "https://elnx-docs.chembio.cz"
    icon = "sym_o_description"
    perm = True


class Support(NavItem):
    name = "support"
    label = "Support"
    target_blank = True
    href = getattr(settings, "SUPPORT_URL", None)
    icon = "sym_o_support_agent"
    perm = True


class NotebookProj(Notebook):

    icon = "sym_o_book_2"
    omit = False

    @property
    def active(self):
        return (
            self._is_active(self.name)
            or self._is_active("projects:browse")
            or self._is_active("notebook:browse")
        )


class BookingElnx(Booking):

    icon = "sym_o_calendar_month"
    omit = False


class ImportElnx(Import):
    omit = False


NAVIGATION = [New, NotebookProj, BookingElnx, ImportElnx]

for nav in [("DOCS_URL", Doc), ("SUPPORT_URL", Support)]:
    if getattr(settings, nav[0], False):
        NAVIGATION.append(nav[1])
