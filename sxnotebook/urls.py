from django_utils.urls import path

from . import views

app_name = "notebook"

urlpatterns = [
    path("", views.NotebookView.as_view(), name="notebook"),
]
