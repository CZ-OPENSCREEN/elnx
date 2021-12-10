import abc
from django.apps import apps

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

    def __init__(self):
        pass

    def file_check(self, of):
        return True, ""

    @classmethod
    def config(cls):
        return {
            "name": cls.name,
            "label": cls.label,
            "component": cls.component,
            "app": apps.get_containing_app_config(cls.__module__).name,
        }
