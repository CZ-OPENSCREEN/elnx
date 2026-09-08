import logging
from typing import override
from django.db.models import QuerySet
from rest_framework import pagination
from rest_framework.exceptions import ParseError
from rest_framework.request import Request
from rest_framework.utils.urls import remove_query_param

logger = logging.getLogger(__name__)


class CursorOrOffsetPagination(pagination.CursorPagination):
    ordering = "id"
    max_page_size = 1000
    page_size_query_param = "limit"
    offset_query_param: str | None = 'offset'
    allow_count = True

    @override
    def get_schema_operation_parameters(self, view):
        params = super().get_schema_operation_parameters(view)
        if self.offset_query_param is not None:
            params.append({
                'name': self.offset_query_param,
                'required': False,
                'in': 'query',
                'description': "Legacy offset for limit+offset based paging",
                'schema': {'type': 'integer'},
            })
        return params

    @override
    def decode_cursor(self, request: Request):
        if (
            self.offset_query_param is not None
            and self.offset_query_param in request.query_params
            and self.cursor_query_param not in request.query_params
        ):
            # support for offset-based paging
            # cursors contain offsets internally, we just have to come up with a sentinel object
            # which will always be before all other objects in the ordering
            try:
                offset = int(request.query_params[self.offset_query_param])
            except ValueError as e:
                raise ParseError("Invalid offset") from e
            if offset < 0:
                raise ParseError("Invalid offset")

            if self.ordering == ("id",):
                # Django is smart enough to not even generate query
                # when we are out of range of the DB type
                sentinel = -2 ** 64
            elif self.ordering == ("-id",):
                sentinel = 2 ** 64
            else:
                logger.warning(
                    "Offset-based paging is not supported due ordering = %s",
                    self.ordering
                )
                raise ParseError("offset-based paging is not supported on this view")

            return pagination.Cursor(offset, False, position=sentinel)

        return super().decode_cursor(request)

    @override
    def paginate_queryset(self, queryset, request, view=None):
        if self.allow_count:
            assert isinstance(queryset, QuerySet)
            self.count = queryset.count()

        return super().paginate_queryset(queryset, request, view)

    @override
    def encode_cursor(self, cursor: pagination.Cursor):
        url = super().encode_cursor(cursor)
        if self.offset_query_param and self.offset_query_param in url:
            # if you used offset= in the URL, don't include it in the next page URL
            return remove_query_param(url, self.offset_query_param)
        return url

    @override
    def get_paginated_response(self, data):
        base = super().get_paginated_response(data)
        if self.allow_count:
            assert isinstance(base.data, dict)
            base.data = {
                "count": self.count,
                **base.data,
            }
        return base
