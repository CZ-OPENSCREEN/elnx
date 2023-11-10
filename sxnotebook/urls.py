from django_utils.urls import path, re_path

from . import views

app_name = "notebook"

urlpatterns = [
    path("", views.NotebookView.as_view(), name="notebook"),
    path("<int:project>", views.NotebookView.as_view(), name="project"),
    path("revision/<int:record>", views.NotebookView.as_view(), name="revision"),
    path(
        "<int:project>/<int:collection>",
        views.NotebookView.as_view(), name="collection"
    ),
    path(
        "<int:project>/<slug:collection_slug>",
        views.NotebookView.as_view(), name="collection-slug"
    ),
    path(
        "upload-file", views.NotebookView.upload_file, name="upload-file"
    ),
    path(
        "add-collection", views.NotebookView.add_collection, name="add-collection"
    ),
    path(
        "record-versions/<int:record>", views.NotebookView.record_versions, name="record-versions"
    ),
    path(
        "get-version/<int:version>", views.NotebookView.get_version, name="get-version"
    ),
    path(
        "get-concept", views.NotebookView.get_concept, name="get-concept",
    ),
    path(
        "get-file/<uuid:fid>", views.NotebookView.get_file, name="get-file",
    ),
    path(
        "image-info/<uuid:fid>/<str:type>", views.NotebookView.image_info, name="image-info",
    ),
    path(
        "get-thumbnail/<uuid:fid>/<str:type>", views.NotebookView.get_file, name="get-thumbnail",
    ),
    path(
        "sign", views.NotebookView.sign, name="sign"
    ),
    path(
        "preview-xls/<uuid:file>", views.NotebookView.preview_xlsx, name="preview-xls"
    ),
    path("import", views.NotebookView.import_file, name="import"),
    path(
        "preview-xls/<uuid:file>/<str:sheet>", views.NotebookView.preview_xlsx,
        name="preview-xls-sheet"
    ),
    path(
        "search", views.NotebookView.search,
        name="search"
    ),
    path(
        "get-child-collections/<int:collection>", views.NotebookView.get_child_collections,
        name="get-child-collections"
    ),
    re_path(
        r"get-records/(?P<project>\d+)(?:/(?P<collection>\d+))?", views.NotebookView.get_records,
        name="get-records"
    ),
    re_path(
        r"get-record-ids/(?P<project>\d+)(?:/(?P<collection>\d+))?",
        views.NotebookView.get_record_ids, name="get-record-ids"
    ),
    path(
        "collection-tree/<int:project>/<int:collection>", views.NotebookView.get_collection_tree,
        name="collection-tree"
    )
]
