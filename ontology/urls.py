from django.urls import path

from . import views

app_name = "ontology"
urlpatterns = [
    path("list", views.list_ontologies, name="list"),
    path(r"<str:name>/search", views.search_ontology, name="search"),
    path(r"<str:name>/node", views.get_node, name="node"),
    path(r"<str:name>/tree", views.get_tree, name="tree"),
    path(r"<str:name>/term", views.get_term, name="term"),
    # path("test", views.Test.as_view()),
    path("ols-search", views.ols_search, name="ols-search"),
    path("ols-ontology", views.ols_ontology, name="ols-ontology"),
    path("ols-ontology-search", views.ols_ontology_search, name="ols-ontology-search"),
]
