from django.shortcuts import render

from screenx.base import ScreenxView

# Create your views here.

class NotebookView(ScreenxView):

    title = "Notebook"
    app = "notebook"

    def init_data(self):
        ret = {
            **super().init_data()
        }
        return ret