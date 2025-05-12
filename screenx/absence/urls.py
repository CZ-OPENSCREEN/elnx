# from django_utils.urls import path as ppath
from .views import AbsenceView

app_name = "absence"

urlpatterns = [
    *AbsenceView.get_urls()
]
