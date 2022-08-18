from rest_framework import pagination


class LimitOffsetPagination(pagination.LimitOffsetPagination):

    def paginate_queryset(self, queryset, request, view=None):
        self.limit = self.get_limit(request)

        if self.limit is None:
            return None

        self.count = self.get_count(queryset)
        if self.limit == -1:
            self.limit = self.count

        self.offset = self.get_offset(request)
        self.request = request
        if self.count > self.limit and self.template is not None:
            self.display_page_controls = True

        if self.count == 0 or self.offset > self.count:
            return queryset.model.objects.none()
        return queryset[self.offset:self.offset + self.limit]

    def get_limit(self, request):
        if (
            self.limit_query_param and self.limit_query_param in request.query_params
            and int(request.query_params[self.limit_query_param]) <= 0
        ):
            return -1
        else:
            return super().get_limit(request)
