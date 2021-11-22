from importlib import import_module

from django.urls import path, include
from django.apps import apps
from rest_framework import routers  # , serializers, viewsets

router = routers.DefaultRouter()

for app in apps.app_configs.values():
    try:
        viewsets = import_module(f"{app.name}.api.urls")
        for vs in viewsets.register:
            router.register(*vs)
    except ModuleNotFoundError:
        pass

app_name = 'api'
urlpatterns = [
    path('', include(router.urls)),
]
