from drf_spectacular.plumbing import build_serializer_context
from api.views import ReadOnlyModelViewSet
from drf_spectacular.openapi import AutoSchema


class ScreenxAutoSchema(AutoSchema):
    def get_response_serializers(self):
        if isinstance(self.view, ReadOnlyModelViewSet):
            return self.view.serializer_class([], many=True, include=["all"], context=build_serializer_context(self.view))
        return super().get_response_serializers()
