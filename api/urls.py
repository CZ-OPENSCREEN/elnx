from django.urls import path, include
from django.contrib.auth import get_user_model
from rest_framework import routers, serializers, viewsets
from . import views

router = routers.DefaultRouter()
router.register('users', views.UserViewSet, basename='User')
router.register('projects', views.ProjectViewSet, basename='Project')
router.register('plates', views.PlateViewSet, basename='Plate')
router.register('experiments', views.ExperimentViewSet, basename='Experiment')
router.register('projecttypes', views.ProjectTypeViewSet, basename='ProjectType')
router.register('projectstates', views.ProjectStateViewSet, basename='ProjectState')
router.register('financingpolicies', views.FinancingPolicyViewSet, basename='FinancingPolicy')


app_name = 'api'
urlpatterns = [
    path('', include(router.urls)),
]