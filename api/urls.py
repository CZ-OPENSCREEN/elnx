from django.urls import path, include  # , re_path
# from django.contrib.auth import get_user_model
from rest_framework import routers  # , serializers, viewsets
from . import views

router = routers.DefaultRouter()
router.register('users', views.UserViewSet, basename='User')
router.register('organizations', views.OrganizationViewSet, basename='Organization')
router.register('projects', views.ProjectViewSet, basename='project')
router.register('experiments', views.ExperimentViewSet, basename='experiment')
router.register('projecttypes', views.ProjectTypeViewSet, basename='ProjectType')
router.register('projectstatuses', views.ProjectStateViewSet, basename='ProjectStatus')
router.register('financingmodels', views.FinancingPolicyViewSet, basename='FinancingModel')
router.register('attachments', views.AttachmentViewSet, basename='Attachment')
router.register('experimentstages', views.ExperimentStageViewSet, basename='ExperimentStage')
router.register('experimenttypes', views.ExperimentTypeViewSet, basename='experiment_type')
router.register('ontologies', views.OntologiesViewSet, basename='Ontology')
router.register('samples', views.SampleViewSet, basename='Sample')
router.register('plates', views.PlateViewSet, basename='Plate')
router.register('reformats', views.ReformatViewSet, basename='Reformat')
router.register('structures', views.StructureViewSet, basename='Structure')
# router.register('testsamples', views.TestSampleViewSet, basename='TestSample')

# router.register('funds', views.FundViewSet, basename='Fund')


app_name = 'api'
urlpatterns = [
    path('', include(router.urls)),
]
