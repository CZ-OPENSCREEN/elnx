import abc

from django.apps import apps
from django.utils import timezone

class ScreenxImport(abc.ABC):

    @abc.abstractproperty
    def name(self):
        pass

    @abc.abstractproperty
    def label(self):
        pass

    @abc.abstractproperty
    def component(self):
        pass

    separate_files = True

    def __init__(self):
        self.now = timezone.now()

    def file_check(self, of):
        return True, {}

    def post_import_check(self):
        return True, []

    @classmethod
    def config(cls):
        return {
            "name": cls.name,
            "label": cls.label,
            "component": cls.component,
            "app": apps.get_containing_app_config(cls.__module__).name,
        }
