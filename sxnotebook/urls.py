from django.urls import include

from screenx.utils.urls import path, re_path

from . import views
from . import zenodo
from . import views_collections
from . import views_comments

app_name = "notebook"
base_urlpatterns = [
    path("<int:project>", views.NotebookView.as_view(), name="project"),
    path("revision/<int:record>", views.NotebookView.as_view(), name="revision"),
    path(
        "<int:project>/<int:collection>",
        views.NotebookView.as_view(), name="collection"
    ),
    path("template", views.NotebookView.as_view(), name="template", kwargs={"template": True}),
    re_path(
        r"(?P<project>\d+)/rec-(?P<recid>\d+)/(?P<version>latest|v\d+)",
        views.NotebookView.as_view(), name="record"
    ),
    path(
        "delete-record/<int:record>", views.NotebookView.as_view(),
        name="record-delete", kwargs={"delete_record": True}
    ),
    path(
        "delete-template/<int:record>", views.NotebookView.as_view(),
        name="delete-template", kwargs={"template": True}
    ),
    path(
        "<int:project>/<slug:collection_slug>",
        views.NotebookView.as_view(), name="collection-slug"
    ),
    path(
        "upload-file", views.NotebookView.upload_file, name="upload-file"
    ),
    # path(
    #     "add-collection", views.NotebookView.add_collection, name="add-collection"
    # ),
    path(
        "record-form", views.NotebookView.record_form, name="record-form",
    ),
    path(
        "record-versions/<int:record>", views.NotebookView.record_versions, name="record-versions"
    ),
    path(
        "get-version/<int:version>", views.NotebookView.get_version, name="get-version"
    ),
    path(
        "get-version-ord/<int:version>", views.NotebookView.get_version_ord, name="get-version-ord"
    ),
    path(
        "get-concept", views.NotebookView.method_view("get_concept"), name="get-concept",
    ),
    path(
        "get-file/<uuid:fid>", views.NotebookView.get_file, name="get-file",
    ),
    path(
        "get-file/<uuid:fid>/<str:name>", views.NotebookView.get_file, name="get-file-name",
    ),
    path(
        "get-json-data/<uuid:fid>", views.NotebookView.get_file, name="get-json-data",
        kwargs={"type": "json"}
    ),
    # path(
    #     "image-info/<uuid:fid>/<str:type>", views.NotebookView.image_info, name="image-info",
    # ),
    path(
        "get-thumbnail/<uuid:fid>/<str:type>", views.NotebookView.get_file, name="get-thumbnail",
    ),
    # path(
    #     "get-file/<int:project>/<int:record>/<uuid:fid>/<str:type>/<str:name>",
    #     views.NotebookView.get_file_new, name="get-file",
    # ),
    # path(
    #     "get-file/<int:project>/<int:record>/<uuid:fid>/<str:type>",
    #     views.NotebookView.get_file_new, name="get-file",
    # ),
    # path(
    #     "get-file/<int:project>/<int:record>/<uuid:fid>",
    #     views.NotebookView.get_file_new, name="get-file",
    # ),
    path(
        "approve", views.NotebookView.approve, name="approve"
    ),
    path(
        "preview-xls/<uuid:file>", views.NotebookView.preview_xlsx, name="preview-xls"
    ),
    path(
        "preview-office/<uuid:file>", views.NotebookView.preview_office, name="preview-office"
    ),
    path(
        "preview-office/<uuid:file>/<str:name>", views.NotebookView.preview_office,
        name="preview-office-name"
    ),
    # path("import", views.NotebookView.import_file, name="import"),
    path(
        "preview-xls/<uuid:file>/<str:sheet>", views.NotebookView.preview_xlsx,
        name="preview-xls-sheet"
    ),
    path(
        "search-autocomplete", views.NotebookView.search_autocomplete,
        name="search-autocomplete"
    ),
    path(
        "search", views.NotebookView.search,
        name="search"
    ),
    re_path(
        r"get-records/(?P<project>\d+)(?:/(?P<collection>\d+))?", views.NotebookView.get_records,
        name="get-records"
    ),
    path(
        "get-templates", views.NotebookView.get_records,
        name="get-templates", kwargs={"template": True}
    ),
    re_path(
        r"get-record-ids/(?P<project>\d+)(?:/(?P<collection>\d+))?",
        views.NotebookView.get_record_ids, name="get-record-ids"
    ),
    path(
        "get-template-ids", views.NotebookView.get_record_ids, name="get-template-ids",
        kwargs={"template": True},
    ),
    re_path(
        r"get-record-collection-ids/(?P<project>\d+)(?:/(?P<collection>\d+))?",
        views.NotebookView.get_record_collection_ids, name="get-record-collection-ids"
    ),
    path(
        "move-records", views.NotebookView.move_records, name="move-records",
    ),
    path(
        "get-child-collections/<int:collection>",
        views_collections.CollectionsView.get_child_collections, name="get-child-collections"
    ),
    path(
        "collection-tree/<int:project>/<int:collection>",
        views_collections.CollectionsView.get_collection_tree, name="collection-tree"
    ),
    path(
        "collection", views_collections.CollectionsView.as_view(), name="collection",
    ),
    path(
        "render-tex/<str:tex>", views.NotebookView.tex, name="render-tex",
    ),
    path(
        "sanitize-html", views.NotebookView.sanitize_html, name="sanitize-html",
    ),
    # re_path("rec-sort", views_collections.RecSort.as_view(), name="rec-sort"),
    re_path(
        r"rec-sort/(?P<project>\d+)(?:/(?P<collection>\d+))?",
        views_collections.RecSort.as_view(), name="rec-sort"
    ),
    path("import-records", views_collections.import_records, name="import-records"),
    path("comment", views_comments.CommentView.as_view(), name="comment"),
    path("comment/rec-<int:recid>", views_comments.CommentView.as_view(), name="comment-rec"),
    # re_path(
    #     r"metadata-template(?:/(?P<pk>\d+))?", views_metadata.MetadataTemplateView.as_view(),
    #     name="metadata-template"
    # ),
    path(
        "start-zenodo-upload/<int:version_id>", zenodo.start_zenodo_upload, name="start-zenodo-upload"
    ),
    path(
        "publish-to-zenodo/<int:upload_id>", zenodo.publish_to_zenodo, name="publish-to-zenodo"
    ),
    path(
        "zenodo-choices/<str:field_name>", zenodo.get_zenodo_choices, name="zenodo-choices"
    ),
    path(
        "zenodo-extra-metadata", zenodo.get_zenodo_extra_metadata, name="zenodo-extra-metadata"
    ),
    path(
        "get-zenodo-upload/<int:record_id>", zenodo.get_zenodo_upload, name="get-zenodo-upload"
    ),

]


urlpatterns = [
    path("", include(views.NotebookBrowse.urls())),
    *base_urlpatterns,
]
