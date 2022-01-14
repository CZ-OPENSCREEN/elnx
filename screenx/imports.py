import abc

from django.apps import apps
from django.utils import timezone


class ScreenxImport(abc.ABC):

    @abc.abstractmethod
    def name(self):
        pass

    @abc.abstractmethod
    def label(self):
        pass

    @abc.abstractmethod
    def component(self):
        pass

    separate_files = True
    extract_archive = False
    ignore_subfolders = False
    import_from_fileimport = False

    def __init__(self):
        self.now = timezone.now()

    def file_check(self, of, *args):
        return True, {}

    def post_import_check(self):
        return True, []

    def run(self, file, **params):
        raise Exception("Not implemented")

    def run_with_fileimport(self, fileimport, **params):
        raise Exception("Not implemented")

    @classmethod
    def config(cls):
        return {
            "name": cls.name,
            "label": cls.label,
            "component": cls.component,
            "app": apps.get_containing_app_config(cls.__module__).name,
        }
