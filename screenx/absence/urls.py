from .views import AbsenceView

app_name = "absence"

urlpatterns = [
    *AbsenceView.get_urls()
]
