from drf_spectacular.views import SpectacularRedocView

class CustomizedSpectacularRedocView(SpectacularRedocView):
    # allow HTML formatting of descriptions
    url = "/api/schema?html=1"

