import logging
import datetime
import re
import types
import json

from bitarray import bitarray
from bitarray.util import ba2hex

from django.http import JsonResponse, HttpResponseBadRequest, HttpRequest, HttpResponseNotAllowed
from django.db import models
from django.urls import reverse
from django.contrib.contenttypes.models import ContentType

from api.renderers import ScreenxJSONEncoder

from .models import CustomFilter
from . import models as sx_models

logger = logging.getLogger(__name__)

STRINGS = (models.CharField, models.TextField)
BOOLS = (models.BooleanField, )
NUMBERS = (models.IntegerField, models.FloatField)
DATES = (models.DateTimeField, models.DateField)


def get_manager(model, get_all=False):
    if get_all and hasattr(model, "objects_all"):
        return model.objects_all
    return model.objects


def filter_attr_string(model, attr, value, mode="contains", all_ids=False, **kwargs):
    if isinstance(value, str):
        value = value.strip()
    q = models.Q()
    if isinstance(value, list):
        q &= models.Q(**{f"{attr}__in": [v.strip() for v in value]})
    else:
        if mode == "contains":
            values = re.split(r"\s+", value)
        else:
            values = [value]
        for val in values:
            q &= models.Q(**{
                f"{attr}__i{mode}": val
            })
    return get_manager(model, all_ids).filter(q).values_list("pk", flat=True)


def filter_fk(model, attr, value, all_ids=False, **kwargs):
    if value is None:
        fil = {
            f"{attr}__isnull": True,
        }
    else:
        fil = {
            f"{attr}{'__in' if isinstance(value, list) else ''}": value
        }
    return get_manager(model, all_ids).filter(**fil).values_list("pk", flat=True)


class FilterMixin:

    @classmethod
    def get_ids(cls, get_all=False):
        # if get_all and hasattr(cls.model, "objects_all"):
        #     manager = cls.model.objects_all
        # else:
        #     manager = cls.model.objects
        return get_manager(cls.model, get_all).all().values_list("pk", flat=True).order_by("pk")

    @classmethod
    def _get_bfp(cls, arr):
        arr.extend([False for x in range(4 - (len(arr) % 4))])
        arr.reverse()
        ba = bitarray(arr)
        return f"0x{ba2hex(ba)}"

    @classmethod
    def get_bfp(cls, ids, ids_all):
        arr = [id in ids for id in ids_all]
        return cls._get_bfp(arr)
        # arr.extend([False for x in range(4 - (len(arr) % 4))])
        # arr.reverse()
        # ba = bitarray(arr)
        # return f"0x{ba2hex(ba)}"

    @classmethod
    def idlist(cls, req):
        ids = list(cls.get_ids(req.GET.get("all")))
        if not cls.idlist_fp:
            return JsonResponse({
                "ids": ids,
            })
        arr = []
        last_id = ids[0] - 1 if ids else 0
        for i in ids:
            diff = i - last_id - 1
            if diff:
                arr.extend([False] * diff)
            arr.append(True)
            last_id = i
        # arr.extend([False for x in range(4 - (len(arr) % 4))])
        # arr.reverse()
        # ba = bitarray(arr)
        # fp = f"0x{ba2hex(ba)}"

        return JsonResponse({
            "from": ids[0] if len(ids) > 0 else 1,
            "fp": cls._get_bfp(arr),
        })

    @classmethod
    def get_all_filters(cls):
        filters = cls.default_filters()
        filters.update(cls.filters)
        return {k: v for k, v in filters.items() if v is not None}

    @staticmethod
    def serialize_filter(f):
        return {
            k: v for k, v in f.items()
            if not isinstance(
                v,
                (
                    types.FunctionType,
                    types.MethodType,
                    classmethod,
                )
            )
        }

    @classmethod
    def get_custom_filters(cls, req):
        if req.user.is_anonymous:
            return []
        else:
            filters = sx_models.CustomFilter.objects.filter(
                objecttype=ContentType.objects.get_for_model(cls.model),
                user=req.user
            )
            return filters

    @classmethod
    def get_prop_details(cls, req: HttpRequest, name: str) -> dict | None:
        try:
            field = cls.model._meta.get_field(name)
            if isinstance(field, (models.FloatField, models.IntegerField)):
                ag = cls.model.objects.filter(**{f"{name}__isnull": False}).aggregate(
                    maxval=models.Max(name), minval=models.Min(name)
                )
                return {
                    "label": getattr(field, "verbose_name", None),
                    "min": ag["minval"],
                    "max": ag["maxval"],
                }
        except Exception:
            logger.warning("get_prop_details failed for '%s'", name, exc_info=True)
        return None

    @classmethod
    def prop_details(cls, req, name):
        return JsonResponse(cls.get_prop_details(req, name))

    @classmethod
    def filter_attributes(cls, req, name):
        f = cls.get_filter(name)
        if "get_attributes" in f:
            return f["get_attributes"](req)
        return {}

    @classmethod
    def get_filters(cls, req):
        # TODO : unify!
        qdict = req.GET if req.method == "GET" else req.POST
        action = qdict.get("action", "list")
        all_ids = False
        try:
            all_ids = bool(int(qdict.get("all", "0")))
        except (ValueError, TypeError):
            pass
        if action == "list":
            flist = [f for f in cls.get_all_filters().values() if f.get("public", True)]
            flist.sort(key=lambda f: f["label"])
            clist = [f.as_json() for f in cls.get_custom_filters(req)]
            return JsonResponse({
                "filters": [
                    cls.serialize_filter(f) for f in flist
                ],
                "custom_filters": clist
            }, encoder=ScreenxJSONEncoder)
        elif action == "filter":
            filters = json.loads(qdict.get("filters", "[]"))
            ids = cls.get_ids(all_ids)
            res = []
            for jsf in filters:
                try:
                    params = jsf.get("value", {})
                    if all_ids:
                        params["get_all"] = True
                    f, bfp, data = cls._filter(ids, jsf["name"], params)
                    f = cls.serialize_filter(f)
                    f["bfp"] = bfp
                    if data:
                        f["data"] = data
                    f["value"] = jsf.get("value", {})
                    if "bool" in jsf:
                        f["bool"] = jsf["bool"]
                    res.append(f)
                except Exception:
                    logger.warning("filter_apply failed for '%s'", jsf.get("name"), exc_info=True)
                    res.append({})
            return JsonResponse({
                "filters": res,
            }, encoder=ScreenxJSONEncoder)
        else:
            raise AssertionError(f"Invalid action={action!r}")

    @staticmethod
    def base_sort(**_):
        return []

    SORT_MAP = {}

    @classmethod
    def get_model_sort(cls, name):
        if name in cls.SORT_MAP:
            return cls.SORT_MAP[name]
        else:
            return cls.base_sort

    @classmethod
    def get_filter(cls, name):
        if name == "pk":
            name = cls.model._meta.pk.name
        elif name == "filter":
            return {
                "name": "filter",
                "label": "Fulltext filter",
                "type": "str",
                "sortable": False,
                "filter": cls.fulltext_filter,
                "filterProps": {"noMode": True},
            }
        elif name == "tags":
            return {
                "name": "tags",
                "label": "Tags",
                "type": "tags",
                "sortable": False,
                "model": f"{cls.model._meta.app_label}.{cls.model._meta.model_name}",
                "filter": lambda value: cls.model.objects.filter(
                    tags__name__in=value
                ).values_list("pk", flat=True),
            }
        elif name in cls.filters:
            return cls.filters[name]

        field = cls.model._meta.get_field(name)

        sort = cls.base_sort
        ftype, fc, extra = None, None, {}
        if field.unique:
            ftype = "id"
            fc = cls.filter_id

            def sort(**_):
                return []
        elif isinstance(field, STRINGS):
            ftype = "str"
            fc = cls.filter_attr_string
            if isinstance(field, models.CharField) and not field.choices:
                sort = cls.fc_attr_factory(cls.sort_attr, field.name)
        elif isinstance(field, NUMBERS):
            ftype = "prop"
            fc = cls.filter_attr_prop
            sort = cls.fc_attr_factory(cls.sort_attr, field.name)
        elif isinstance(field, BOOLS):
            ftype = "bool"
            fc = cls.filter_attr_bool
            sort = cls.fc_attr_factory(cls.sort_attr, field.name)
        elif isinstance(field, models.ForeignKey):
            ftype = "select"
            model = field.related_model
            extra["model"] = f"{model._meta.app_label}.{model._meta.model_name}"
            extra["modelAutocomplete"] = reverse("model-autocomplete")
            fc = cls.filter_fk
            sort = cls.get_model_sort(name)
        elif isinstance(field, DATES):
            ftype = "date"
            fc = cls.filter_attr_date
            sort = cls.fc_attr_factory(cls.sort_attr, field.name)
        else:
            return False

        fr = {
            "name": field.name,
            "label": field.verbose_name,
            "type": ftype,
            "sort": sort,
            "sortable": sort is not cls.base_sort,
            "filter": cls.fc_attr_factory(fc, field.name),
        }
        if field.choices:
            fr["choices"] = field.choices
            fr["type"] = "select"

        if field.null:
            fr["null"] = True
        fr.update(extra)
        return fr

    @classmethod
    def default_filters(cls):
        res = {}
        for field in cls.model._meta.fields:
            f = cls.get_filter(field.name)
            if f:
                res[field.name] = f
        if hasattr(cls.model, "tags"):
            res["tags"] = cls.get_filter("tags")
        return res

    @staticmethod
    def fc_attr_factory(fc, attr):

        def ret(**kwargs):
            return fc(attr, **kwargs)
        return ret

    @classmethod
    def sort_attr(cls, attr, **_):
        return list(cls.model.objects.all().order_by(attr).values_list("pk", flat=True))

    @classmethod
    def fulltext_filter(cls, value, mode="contains", get_all=False, **kwargs):
        pk_field = cls.get_edit_class().pk_field
        pks = []
        try:
            pks.append(cls.model.objects.values_list("pk", flat=True).get(**{pk_field: value}))
        except ValueError:
            pass  # PK field type mismatch
        except Exception:
            logger.warning("fulltext_filter PK filter failed", exc_info=True)
        q = models.Q()
        fields = cls.fulltext_fields or []
        if not fields:
            for f in cls.model._meta.fields:
                if isinstance(f, (models.CharField, models.TextField)):
                    fields.append(f.name)

        if mode == "contains":
            values = re.split(r"\s+", value)
        else:
            values = [value]

        for val in values:
            if val:
                sq = models.Q()
                for f in fields:
                    if callable(f):
                        fltr: dict = f(value, mode)
                    else:
                        fltr = {f"{f}__i{mode}": val}
                    sq |= models.Q(**fltr)
                q &= sq
        return [*pks, *get_manager(cls.model, get_all).filter(q).values_list("pk", flat=True)]

    @classmethod
    def filter_attr_string(cls, attr, value, mode="contains", get_all=False, **kwargs):
        return filter_attr_string(cls.model, attr, value, mode, **kwargs)

    @staticmethod
    def num_filter(attr, value, value2=None, mode="exact"):
        if mode == "range":
            f = {
                f"{attr}__gte": value,
                f"{attr}__lte": value2,
            }
        else:
            if isinstance(value, list):
                f = {f"{attr}__in": value}
            else:
                f = {
                    f"{attr}__{mode}": value
                }
        return f

    @classmethod
    def filter_attr_num(cls, attr, value, value2=None, mode="exact", get_all=False, **kwargs):
        nf = cls.num_filter(attr, value, value2, mode)
        return get_manager(cls.model, get_all).filter(**nf).values_list("pk", flat=True)

    @classmethod
    def filter_attr_prop(cls, attr, min, max, get_all=False, **kwargs):
        return get_manager(cls.model, get_all).filter(
            **{
                f"{attr}__gte": min,
                f"{attr}__lte": max,
            }
        ).values_list("pk", flat=True)

    @staticmethod
    def bool_filter(attr, value):
        f = {f"{attr}": value}
        return f

    @classmethod
    def filter_attr_bool(cls, attr, value, get_all=False):
        nf = cls.bool_filter(attr, value)
        return get_manager(cls.model, get_all).filter(**nf).values_list("pk", flat=True)

    @classmethod
    def filter_fk(cls, attr, value, get_all=False, **kwargs):
        return filter_fk(cls.model, attr, value, get_all)
        # if value is None:
        #     fil = {
        #         f"{attr}__isnull": True,
        #     }
        # else:
        #     fil = {
        #         f"{attr}{'__in' if isinstance(value, list) else ''}": value
        #     }
        # return cls.model.objects.filter(**fil).values_list("pk", flat=True)

    @classmethod
    def filter_id(cls, attr, values, get_all=False, **kwargs):
        v2idx = {}
        if isinstance(values, str):
            values = [v for v in re.split(",| |\n", values) if v]
        for idx, val in enumerate(values):
            v2idx[str(val)] = idx
        try:
            res = list(
                get_manager(cls.model, get_all).filter(
                    **{f"{attr}__in": values}
                ).values_list("pk", attr)
            )
        except ValueError:
            res = []

        ids = [x[0] for x in res]
        res.sort(key=lambda x: v2idx[str(x[1])])
        ids_order = [x[0] for x in res]

        aux = {"ids": ids_order}

        missing = set(values) - set([str(attr) for pk, attr in res])
        if missing:
            aux["missing"] = list(missing)

        return ids, aux

    @classmethod
    def process_attr_date(cls, date=None, date2=None, mode="exact", **kwargs):
        fmt = "%Y/%m/%d"
        date = datetime.datetime.strptime(date, fmt)
        if mode == "gt":
            mode = "gte"
            date += datetime.timedelta(days=1)
        elif mode == "lte":
            mode = "lt"
            date += datetime.timedelta(days=1)
        date2 = datetime.datetime.strptime(date2, fmt) if date2 else None
        if mode == "exact":
            mode = "range"
            date2 = date
        if mode == "range":
            date = datetime.datetime.combine(date, datetime.time.min)
            date2 = datetime.datetime.combine(date2, datetime.time.max)
        return date, date2, mode

    @classmethod
    def filter_attr_date(cls, attr, date=None, date2=None, mode="exact", get_all=False, **kwargs):
        if mode == "null":
            return cls.model.objects.filter(
                **{f"{attr}__isnull": True}
            ).values_list("pk", flat=True)

        return cls.filter_attr_num(
            attr,
            *cls.process_attr_date(date, date2, mode),
            get_all=get_all, **kwargs
        )

    @classmethod
    def _filter(cls, ids, name, params):
        f = cls.get_filter(name)
        data = bfp = None
        try:
            res = f["filter"](**params)
            if res is None:
                return f, bfp, data
            if isinstance(res, tuple):
                res, data = res
            res = set(res)
            bfp = cls.get_bfp(res, ids)
        except Exception as e:
            logger.exception("filter %s %s(%r) failed: %s", cls.model, name, params, e)
        return f, bfp, data

    @classmethod
    def filter(cls, req: HttpRequest, name: str):
        if req.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        req_body = json.loads(req.body)
        all_ids = False
        try:
            all_ids = bool(req_body.get("all", 0))
        except (ValueError, TypeError):
            pass
        params = req_body.get("params", {})
        ids = cls.get_ids(all_ids)
        if all_ids:
            f = cls.get_filter(name)
            if f["type"] == "id":
                params["get_all"] = True
        f, bfp, data = cls._filter(ids, name, params)
        res = {
            "bfp": bfp
        }
        if data:
            res["data"] = data

        return JsonResponse(res)

    @classmethod
    def save_custom_filter(cls, request):
        filters = request.POST.get("filters")
        name = request.POST.get("name")
        if name and filters and not request.user.is_anonymous:
            fltr, created = CustomFilter.objects.get_or_create(
                name=name,
                user=request.user,
                objecttype=ContentType.objects.get_for_model(cls.model)
            )
            fltr.filters = json.loads(filters)
            fltr.save()
            return JsonResponse({"created": created, "filter": fltr.as_json()})
        else:
            return HttpResponseBadRequest("Nothing to save")

    @classmethod
    def delete_custom_filter(cls, request):
        name = request.POST.get("name")
        if name and not request.user.is_anonymous:
            try:
                CustomFilter.objects.get(
                    name=name,
                    user=request.user,
                    objecttype=ContentType.objects.get_for_model(cls.model)
                ).delete()
                return JsonResponse({"deleted": True})
            except CustomFilter.DoesNotExist:
                return JsonResponse({"deleted": False})
        else:
            return JsonResponse({"deleted": False})
