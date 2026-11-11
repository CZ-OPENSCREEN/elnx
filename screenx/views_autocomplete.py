import json
import logging
import re
from typing import Any, cast

from django.apps import apps
from django.conf import settings
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import models
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.utils.module_loading import import_string
from rest_framework.serializers import Serializer

from screenx.models import User

logger = logging.getLogger(__name__)


def model_autocomplete_core(
    user: User,
    model: type[models.Model], query: str | None = None, pks=None, prefilter=None,
    exclude_fields=None, max_length=50, prefilter_exclude=None, nks=None
) -> tuple[list[dict[str, Any]] | None, int]:
    from screenx.models import AutocompleteConfig

    config = getattr(model, "autocomplete_config", None)
    if not isinstance(config, AutocompleteConfig):
        raise Exception(
            f"Model {model} does not support autocomplete. Add the autocomplete_config field."
        )

    perms = config.perms or [f"{model._meta.app_label}.view_{model._meta.model_name}"]
    if perms == "anyone":
        if getattr(settings, "URLS_BASE_SECURED", True) and user.is_anonymous:
            raise PermissionDenied()
    elif not user.has_perms(perms):
        # raise PermissionDenied()
        raise Exception(
            "Temporary exception to know that our permissions are wrong: "
            f"{model} autocomplete not accessible by {user}"
        )

    prefilter = config.validate_filter(prefilter or {})
    prefilter_exclude = config.validate_filter(prefilter_exclude or {})
    exclude_fields = set(exclude_fields or [])

    dbquery = model.objects.filter(**prefilter).exclude(**prefilter_exclude)
    if config.filter:
        dbquery = config.filter(dbquery)

    res = []
    if nks:
        pks = []
        for nk in nks:
            try:
                pks.append(str(model.objects.get_by_natural_key(nk).pk))  # pyrefly: ignore[missing-attribute]
            except model.DoesNotExist:
                pass
    if pks:
        pk2idx = {pk: idx for idx, pk in enumerate(pks)}
        objs = dbquery.filter(pk__in=pks).select_related()
        count = objs.count()
        for obj in objs:
            res.append(obj)
        res.sort(key=lambda x: pk2idx[str(x.pk)])
    else:
        assert query is not None
        get_all = False
        if query == "__GET__":
            get_all = True
            if max_length and (count := dbquery.count()) > max_length:
                return None, count
        q = models.Q()
        pk_obj = None
        if not get_all:
            id_fields = config.id_fields or []
            fields = config.fields

            id_q = models.Q()
            for idf in id_fields:
                if idf == "pk":
                    field = model._meta.pk
                else:
                    field = model._meta.get_field(idf)
                assert isinstance(field, models.Field)
                try:
                    query_cast = field.to_python(query)
                    id_q |= models.Q(**{idf: query_cast})
                except ValidationError:
                    pass
            if id_q:
                pk_obj = dbquery.filter(id_q).first()

            for qp in re.split(r"\s+", query):
                oq = models.Q()
                for field in fields:
                    if field in exclude_fields:
                        continue
                    if getattr(settings, "UNACCENT", None) is False:
                        oq |= models.Q(**{f"{field}__icontains": qp})
                    else:
                        oq |= models.Q(**{f"{field}__unaccent__icontains": qp})
                q &= oq

        if pk_obj:  # pk goes on first
            res.append(pk_obj)
        dbquery = dbquery.filter(q)
        if pk_obj:  # if we already got object by pk, remove it from the rest of the query
            dbquery = dbquery.exclude(pk=pk_obj.pk)
        if config.order_by:
            dbquery = dbquery.order_by(config.order_by)
        for obj in dbquery.select_related()[0:(max_length - (1 if pk_obj else 0))]:
            res.append(obj)
        if len(res) == max_length:
            count = dbquery.count() + (1 if pk_obj else 0)
        else:
            count = len(res)

    if config.serializer == "pk_label":
        serialized = []
        for obj in res:
            r = {"_label": str(obj), "pk": obj.pk}
            if hasattr(obj, "natural_key"):
                r["_natural_key"] = obj.natural_key()
            serialized.append(r)
        return serialized, count

    if config.serializer == 'auto':
        # auto-discover based on naming conventions
        module_name = model.__module__
        class_name = model.__name__
        assert module_name.endswith(".models")
        serializer = import_string(
            f"{module_name.removesuffix('.models')}.api.serializers.{class_name}Serializer"
        )
    elif isinstance(config.serializer, str):
        serializer = import_string(config.serializer)
    else:
        serializer = config.serializer
    if not issubclass(serializer, Serializer):
        raise Exception(f"{serializer} is not a serializer")
    if serializer.Meta.model != model:
        raise Exception(f"{serializer} does not serialize {model}")
    serialized = cast('list[dict[str, Any]]', serializer(res, many=True, **config.serializer_params).data)

    return serialized, count


def model_autocomplete(req: HttpRequest) -> HttpResponse:
    m = req.GET["model"]
    prefilter = req.GET.get("prefilter")
    prefilter_exclude = req.GET.get("prefilter_exclude")
    # order_by = req.GET.get("order_by")
    exclude_fields = set()
    exclude_fields.update(req.GET.getlist("exclude_fields[]"))
    if prefilter:
        prefilter = json.loads(prefilter)
    if prefilter_exclude:
        prefilter_exclude = json.loads(prefilter_exclude)
    # else:
    #     prefilter = {}

    ps = m.split(".")
    app = apps.get_app_config(".".join(ps[:-1]))
    model = app.get_model(ps[-1])
    pks = req.GET.getlist("pk", req.GET.getlist("pk[]"))
    nks = req.GET.getlist("nk", req.GET.getlist("nk[]"))
    params = {
        # "model": model,
        "exclude_fields": exclude_fields,
        "prefilter": prefilter,
        "prefilter_exclude": prefilter_exclude,
    }
    if nks:
        params["nks"] = nks
    elif pks:
        params["pks"] = pks
    else:
        params["query"] = req.GET["q"]

    if req.GET.get("get_all", False):
        params["max_length"] = False

    res, count = model_autocomplete_core(req.user, model, **params)
    return JsonResponse({
        "results": res,
        "count": count,
    })
