from typing import Any
from typing import Callable
from typing import Mapping
import abc
import json
import io
import csv
import math
from django.utils.http import content_disposition_header
import pytz

import pandas

from django.http import HttpResponse, StreamingHttpResponse, HttpResponseBadRequest, JsonResponse
from django.db import models
from django.utils import timezone
from django_utils.middleware import set_current_user

from screenx import utils


class ExportFormat(abc.ABC):

    def __init__(self, ids, exports=None):
        self.exports = exports
        self.ids = ids

    @property
    @abc.abstractmethod
    def name(self) -> str:
        pass

    @property
    @abc.abstractmethod
    def label(self) -> str:
        pass

    @property
    @abc.abstractmethod
    def extension(self) -> str:
        pass

    async_export = False
    streaming = False
    export_batch_size = 1000
    serialize_many = False
    join = ""
    content_type = "application/octet-stream"

    # overrides for default browse settings
    include = None
    exclude = None

    def get_async(self) -> Mapping[str, str | None]:
        return {"async": None, "name": None}

    @abc.abstractmethod
    def format(self, obj, batch_idx, batches, object_idx=None, objects=None):
        pass

    def batch(self, objs):
        """
        Aux method that is called for each batch e.g. to fetch additional data
        """
        pass

    max = None
    min = None

    @classmethod
    def serialize(cls):
        return {
            "name": cls.name,
            "label": cls.label,
            "streaming": cls.streaming,
            "async": cls.async_export,
            "max": cls.max,
            "min": cls.min,
        }


class UIExport(abc.ABC):

    @property
    @abc.abstractmethod
    def name(self) -> str:
        pass

    @property
    @abc.abstractmethod
    def label(self) -> str:
        pass

    @property
    @abc.abstractmethod
    def module(self) -> str:
        pass

    @property
    @abc.abstractmethod
    def component(self) -> str:
        pass

    max = None
    min = None

    @classmethod
    def serialize(cls):
        return {
            "name": cls.name,
            "label": cls.label,
            "component": {
                "module": cls.module,
                "name": cls.component,
            },
            "max": cls.max,
            "min": cls.min,
        }


class ExportJSON(ExportFormat):
    name = "json"
    label = "JSON"
    extension = ".json"
    streaming = True
    join = "\n"
    content_type = "application/json"

    # allowed_types = (str, int, float, bool, type(None), list, dict)

    # @classmethod
    # def val(cls, v):
    #     if isinstance(v, list):
    #         return cls.filter_list(v)
    #     elif isinstance(v, dict):
    #         return cls.filter_dict(v)
    #     else:
    #         return v

    # @classmethod
    # def filter_dict(cls, d):
    #     return {
    #         k: cls.val(v) for k, v in d.items() if isinstance(v, cls.allowed_types)
    #     }

    # @classmethod
    # def filter_list(cls, lst):
    #     return [cls.val(i) for i in lst if isinstance(i, cls.allowed_types)]

    def format(self, obj, batch_idx, batches, object_idx=None, objects=None):
        # res = json.dumps(self.filter_dict(obj))
        res = json.dumps(obj)
        if batch_idx == 0 and object_idx == 0:
            res = f"[\n{res}"
        if batch_idx == batches - 1 and object_idx == objects - 1:
            res = f"{res}\n]"
        return res


class ExportCSV(ExportFormat):
    name = "csv"
    extension = ".csv"
    label = "CSV"
    streaming = True
    join = "\n"
    serialize_many = True

    default_headers = None
    content_type = "text/csv"

    handle_header: dict[str, Callable[[dict[str, Any]], Any]] = {
        "tags": lambda o: "; ".join(o["tags"])
    }
    exclude_headers = set()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.headers = [*(self.default_headers or [])]
        self.headers_extended = False

    def ensure_headers(self, objs):
        if not self.headers:
            self.headers = list([
                key for key in objs[0].keys()
                if key not in self.exclude_headers and not key.startswith("_") and key != "pk"
            ])
        if not self.headers_extended:
            self.headers_extended = True
            hs = set(self.headers)
            ss = set(self.handle_header.keys())
            self.headers.extend(ss - hs)

    def get_value(self, header, obj):
        return None

    def get_row(self, obj):
        row = {}
        for h in self.headers:
            handle = self.handle_header.get(h)
            val = self.get_value(h, obj)
            if val is None:
                if handle:
                    val = handle(obj)
                else:
                    val = obj.get(h)
            if isinstance(val, dict) and "_label" in val:
                val = val["_label"]
            if val is not None and not isinstance(val, (list, dict)):
                row[h] = val
            if h == "tags" and val:  # handler already put it to string
                row[h] = val  # ";".join(val)
        return row

    def format(self, objs, batch_idx, batches, object_idx=None, objects=None):
        self.ensure_headers(objs)
        sio = io.StringIO()
        writer = csv.DictWriter(sio, fieldnames=self.headers)
        if batch_idx == 0:
            writer.writeheader()
        for obj in objs:
            row = self.get_row(obj)
            if isinstance(row, list):
                writer.writerows(row)
            else:
                writer.writerow(row)
        return sio.getvalue()


class ExportXLS(ExportFormat):

    name = "excel"
    label = "Excel"
    extension = ".xlsx"
    serialize_many = True
    content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    csv_export = "csv"

    def format(self, objs, batch_idx, batches, object_idx=None, objects=None):
        csv_format = self.exports[self.csv_export](self.ids)
        csv_format.ensure_headers(objs)
        csv_format.batch(objs)
        bio = io.BytesIO()
        headers = csv_format.headers
        with pandas.ExcelWriter(bio, engine='xlsxwriter') as writer:
            rows = []
            for obj in objs:
                rows_dict = csv_format.get_row(obj)
                if not isinstance(rows_dict, list):
                    rows_dict = [rows_dict]
                for row_dict in rows_dict:
                    row = [
                        row_dict.get(h, "") for h in headers
                    ]
                    rows.append(row)
            df = pandas.DataFrame(rows, columns=headers)
            df.to_excel(writer, index=False)
        return bio.getvalue()


class ExportMixin:

    @classmethod
    def export_objects(cls, ids):
        return cls.model.objects.filter(pk__in=ids).order_by(
            utils.order_by_pks(ids)
        ).select_related()
        # return getattr(cls.model, "objects_all", cls.model.objects).filter(pk__in=ids).order_by(
        #     utils.order_by_pks(ids)
        # ).select_related()

    @classmethod
    def get_include_exclude(cls, export_obj):
        Model = cls.serializer.Meta.model
        include = [*(
            cls.export_include if export_obj.include is None
            else export_obj.include
        )]
        exclude = [*(
            cls.export_exclude if export_obj.exclude is None
            else export_obj.exclude
        )]
        for fld in Model._meta.fields:
            if isinstance(fld, models.ForeignKey):
                if fld.name not in include and fld.name not in exclude:
                    include.append(fld.name)

        if hasattr(Model, 'tags') and "tags" not in exclude and "tags" not in include:
            include.append("tags")
        return tuple(include), tuple(exclude)

    def export_iterator(self, ids, export_obj: ExportFormat):
        bs = export_obj.export_batch_size
        batches = math.ceil(len(ids) / bs)

        buffer = []
        # cfg_obj = cfg()
        include, exclude = self.get_include_exclude(export_obj)
        # we gotta explicitly re-set current user cause this informating is lost in streaming
        # response and there might be some permission-related consequences
        req = getattr(self, "request", None)
        if req is not None:
            set_current_user(self.request.user)
        for bi in range(batches):
            id_slice = ids[bi * bs:bi * bs + bs]
            objs = []
            # query = self.get_object(id_slice)
            query = self.export_objects(id_slice)
            objects = query.count()
            for oi, d in enumerate(
                self.serializer(
                    query,
                    many=True,
                    include=include,
                    exclude=exclude,
                    hooks=getattr(self, "_hook_include", {}).get("export", []),
                ).data
            ):
                if export_obj.serialize_many:
                    objs.append(d)
                else:
                    buffer.append(
                        export_obj.format(
                            d, batch_idx=bi, batches=batches, object_idx=oi, objects=objects
                        )
                    )
            if objs:
                export_obj.batch(objs)
                buffer.append(export_obj.format(objs, batch_idx=bi, batches=batches))
            else:
                export_obj.batch(buffer)
            if bi == batches - 1:
                if self.download_token:
                    self.response.set_cookie("downloadFinished", self.download_token, max_age=5)

            yield export_obj.join.join(buffer)
            buffer = []

    @classmethod
    def export_ids(cls, post):
        return post["ids"].split(",")

    def export(self):
        resp = None
        try:
            frm = self.request.POST.get("format", "csv")
            self.download_token = self.request.POST.get("downloadToken")
            ids = self.export_ids(self.request.POST)
            id2idx = {i: idx for idx, i in enumerate(ids)}
            # double check IDS because of permissions
            ids = list(self.model.objects.filter(pk__in=ids).values_list("pk", flat=True))
            ids.sort(key=lambda i: id2idx[str(i)])
            export_cls = self.exports.get(frm)
            if export_cls is None:
                return HttpResponseBadRequest(f"Export format {frm} not recognized.")

            export_obj = export_cls(ids, self.exports)
            if export_obj.async_export:
                return JsonResponse(export_obj.get_async())
            if export_obj.streaming:
                resp = StreamingHttpResponse(self.export_iterator(ids, export_obj))
                self.response = resp
                resp["X-Accel-Buffering"] = "no"
            else:
                include, exclude = self.get_include_exclude(export_obj)

                resp = HttpResponse(
                    export_obj.format(
                        self.serializer(
                            self.export_objects(ids),
                            many=True,
                            include=include,
                            exclude=exclude,
                        ).data,
                        batch_idx=None,
                        batches=None,
                    )
                )

            name = self.model._meta.model_name
            tz = pytz.timezone("Europe/Prague")
            now = timezone.now().astimezone(tz)
            timestamp = now.strftime("%Y-%m-%d_%H-%M-%S")
            resp["Content-Disposition"] = (
                content_disposition_header(
                    True, f"export_{name}_{timestamp}{export_cls.extension}"
                )
            )

            if self.download_token:
                resp.set_cookie("downloadFinished", self.download_token, max_age=5)

            return resp
        except Exception as e:
            raise
            resp = HttpResponse(str(e))
            if self.download_token:
                resp.set_cookie("downloadFinished", self.download_token, max_age=5)
            raise
            resp["Content-Disposition"] = (
                f"attachment; filename=export_error.txt"
            )
            if self.download_token:
                resp.set_cookie("downloadFinished", self.download_token, max_age=5)
            return resp
