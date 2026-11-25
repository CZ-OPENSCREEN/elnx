from sxnotebook.apps import SxnotebookConfig


class NotebookApp(SxnotebookConfig):
    autohook_urls = False

    def ready(self):
        from elnx.views import ElnxProjectBrowse
        super().ready()
        self.hook_browse(ElnxProjectBrowse)
