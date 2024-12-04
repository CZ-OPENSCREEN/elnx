from django.http import JsonResponse


class StatMixin(object):
    stat_fields = []
    stat_enabled = False

    @classmethod
    def get_stats(cls, req):
        return JsonResponse({"stat_fields": cls.stat_fields})
