import base64
# import html
import os
import re
import json
import shutil
import pathlib
from collections import defaultdict
import mimetypes
import datetime
import curses
import logging
import io
import math
# import codecs
import csv
import tempfile
from typing import Iterable, Any, Callable, cast, Sequence, Iterator
# import urllib.parse
from django.core.files import File
from django.db.backends.utils import CursorWrapper
import secrets
from django.utils.datastructures import MultiValueDict
import pandas
# from wsgiref.util import FileWrapper
from charset_normalizer import from_bytes

from django.shortcuts import render
from django.apps import apps
from django.http import (
    FileResponse, HttpRequest, HttpResponse, HttpResponseBase,
    JsonResponse, QueryDict, StreamingHttpResponse, Http404
)
from django.db import models, transaction, connections
from django.db.models.expressions import RawSQL
from django.conf import settings
from django.http.multipartparser import MultiPartParser
from django.contrib.contenttypes import models as ct_models
from django.utils.module_loading import import_string
from django.utils.http import content_disposition_header
from django.core.exceptions import ValidationError, PermissionDenied
from django_utils.middleware import get_current_request
from django.urls import reverse
from rest_framework.serializers import Serializer
from taggit import models as tg_models

from .file_utils import join_path

logger = logging.getLogger(__name__)


def dictfetchall(cursor: CursorWrapper):
    "Return all rows from a cursor as a dict"

    if cursor.description is not None:
        columns = [col[0] for col in cursor.description]

        return [
            dict(zip(columns, row))
            for row in cursor.fetchall()
        ]

    else:
        return []


def get_cursor(db="default") -> CursorWrapper:
    cursor = connections[db].cursor()
    return cursor


def sql(sql_val, params=None, db="default") -> list[dict[str, Any]]:
    cursor = get_cursor(db)
    cursor.execute(sql_val, params)
    return dictfetchall(cursor)


class ArrayToString(models.Func):
    template = "%(function)s(%(expressions)s, '%(delimiter)s')"

    def __init__(self, expression, delimiter, *, function='array_to_string'):
        self.function = function
        super().__init__(expression, delimiter=delimiter, output_field=models.TextField())


def json_dir2data(datadir):
    res = {}
    lists = defaultdict(list)
    dirpath = os.path.join(tempfile.gettempdir(), datadir)
    files = os.listdir(dirpath)
    files.sort()
    list_pattern = re.compile(r"_list_(\d+)_(.+)")
    for f in files:
        fn, ext = os.path.splitext(f)
        if ext.lower() == ".json":
            fpath = os.path.join(dirpath, f)
            data = None
            with open(fpath, "r") as r:
                data = json.load(r)
            m = list_pattern.match(fn)
            if m:
                fi, fn = m.groups()
                # if fn not in lists:
                #     lists[fn] = []
                lists[fn].append((int(fi), data))
            else:
                res[fn] = data
    for ln, lds in lists.items():
        lds.sort(key=lambda x: x[0])
        rl = []
        for _, ld in lds:
            rl.extend(ld)
        res[ln] = rl
        # res[ln] = map(lambda x: x[1], ld)
    return res


def get_next_id(model_class: type[models.Model]):
    """ Manually assigns model ID from the PostgreSQL serial sequence """
    table = model_class._meta.db_table
    id_column = model_class._meta.pk.name
    with get_cursor() as cur:
        cur.execute("SELECT nextval(pg_get_serial_sequence(%s, %s))", [table, id_column])
        return cur.fetchone()[0]


def setify(records, field=None) -> set[Any]:
    result = set()

    if len(records):

        if field is None:
            field = list(records[0].keys())[0]

        if isinstance(records[0], dict):
            result = {x[field] for x in records}
        else:
            result = {getattr(x, field) for x in records}

    return result


def group_by(records, field):
    field2records = defaultdict(list)

    if len(records):
        records = list(records)
        field = field if isinstance(field, list) else [field]

        if type(records[0]) in (dict, list, tuple):
            for r in records:
                key = "_".join([str(r[k]) for k in field]) if len(field) > 1 else r[field[0]]
                field2records[key].append(r)

        else:
            for r in records:
                key = "_".join(
                    [str(getattr(r, k)) for k in field]
                ) if len(field) > 1 else getattr(r, field[0])
                field2records[key].append(r)

    return dict(field2records)


def group_by_fn[T, U](records: Iterable[T] | None, key: Callable[[T], U], default_keys: Iterable[U] = ()) -> dict[U, list[T]]:
    groups: dict[U, list[T]] = {k: [] for k in default_keys}
    for x in records or ():
        k = key(x)
        if not (group := groups.get(k)):
            groups[k] = (group := [])
        group.append(x)
    return groups


@transaction.atomic
def bulk_store(objects, table=None, app=None):
    logger.debug("STORE %d OBJECTS", len(objects))
    if table is None or app is None:
        for obj in objects:
            obj.save()

    else:
        apps.get_model(app, table).objects.bulk_create(objects)


def rename_dict[T](source: dict[str, T], **kwargs: str) -> dict[str, T]:
    """
    rename_dict({'a': 1, 'b': 2}, a="b", b="a", x="a")
        -> {'a': 2, 'b': 1, 'x': 1}
    """
    new = {**source}
    for fr in kwargs.values():
        new.pop(fr, None)
    for to, fr in kwargs.items():
        new[to] = source[fr]
    return new


def rename_dicts[T](source: Iterable[dict[str, T]], **kwargs: str) -> Iterable[dict[str, T]]:
    return (rename_dict(s, **kwargs) for s in source)


def order_by_pks(ids, field="pk"):
    """
        Preserve order of objects in queryset given by PKs

        Usage: Model.objects.filter(pk__in=pks).order_by(order_by_pks(pks))
    """
    return models.Case(
        *[models.When(then=pos, **{field: i}) for pos, i in enumerate(ids)]
    )


def dumps(obj):
    from api.renderers import ScreenxJSONEncoder
    return json.dumps(obj, cls=ScreenxJSONEncoder)


def _model_autocomplete(
    user,
    model: type[models.Model], query: None | str = None, pks=None, prefilter=None,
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
                pks.append(str(model.objects.get_by_natural_key(nk).pk))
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


def model_autocomplete(req):
    m = req.GET["model"]
    prefilter = req.GET.get("prefilter")
    prefilter_exclude = req.GET.get("prefilter_exclude")
    # order_by = req.GET.get("order_by")
    exclude_fields = set()
    for ef in req.GET.getlist("exclude_fields[]"):
        exclude_fields.add(ef)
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

    res, count = _model_autocomplete(req.user, model, **params)
    return JsonResponse({
        "results": res,
        "count": count,
    })


def parse_request_data(request: HttpRequest) -> tuple[QueryDict, MultiValueDict[str, File]]:
    bio = io.BytesIO(request.body)
    data, files = MultiPartParser(request.META, bio, []).parse()
    return data, files


class ImportFiles:

    def __init__(self, user, *, root_dir: str | None = None):
        self.user = user
        self.root_dir = root_dir or settings.MEDIA_ROOT

    @property
    def user_dir(self):
        return join_path(self.root_dir, "import", "stage", self.user.username)

    def finished_dir(self, itype):
        now = datetime.datetime.now()
        now_str = now.strftime("%Y%m%d-%H%M%S")
        return join_path(
            self.root_dir, "import", "finished",
            f"{now_str}_{self.user.username}_{itype}"
        )

    def type_dir(self, itype):
        if not os.path.exists(self.user_dir):
            os.makedirs(self.user_dir)
        if os.path.isabs(itype):
            itype = os.path.relpath(itype, self.user_dir)
        return join_path(self.user_dir, itype)

    def dir_meta(self, itype):
        return join_path(self.type_dir(itype), "__meta.json")

    def file_path(self, itype, filename):
        return join_path(self.type_dir(itype), filename)

    def meta_file(self, filename):
        return f"{filename}.json"

    def meta_path(self, itype, filename):
        itd = self.type_dir(itype)
        if not os.path.exists(itd):
            os.makedirs(itd)
        if os.path.isabs(filename):
            filename = os.path.basename(filename)
        return join_path(itd, self.meta_file(filename))

    def get_meta(self, itype, filename=None):
        if filename:
            mp = self.meta_path(itype, filename)
        else:
            mp = self.dir_meta(itype)
        if os.path.exists(mp):
            with open(mp, "r") as o:
                return json.load(o)
        return {}

    def _write_atomic(self, path, mode, write):
        """
        Not exactly transactional, but at least it won't let the file
        in a corrupted state if JSON serializer crashes
        """

        token = secrets.token_urlsafe(5)
        tmp_path = f"{path}.{token}.tmp"
        try:
            with open(tmp_path, mode) as file:
                write(file)
            os.rename(tmp_path, path)
        finally:
            try:
                os.remove(tmp_path)
            except FileNotFoundError:
                pass

    def write_meta(self, itype, filename=None, data=None):
        if filename:
            mp = self.meta_path(itype, filename)
        else:
            mp = self.dir_meta(itype)
        self._write_atomic(mp, "w", lambda o: json.dump(data or {}, o))

    def update_meta(self, itype, filename=None, data=None):
        m = self.get_meta(itype, filename)
        m.update(data or {})
        self.write_meta(itype, filename, m)

    def upload(self, of, itype, check=None):
        dir_path = self.type_dir(itype)
        pathlib.Path(dir_path).mkdir(parents=True, exist_ok=True)

        basename = os.path.basename(of.name)
        file_path = self.file_path(itype, basename)
        self._write_atomic(file_path, "wb", lambda w: w.write(of.read()))

        meta = self.get_meta(itype, basename)
        if check:
            meta["check"] = check
        elif "check" in meta:
            del meta["check"]
        meta["content_type"] = of.content_type
        mp = self.dir_meta(itype)
        if not os.path.exists(mp):
            self.write_meta(itype, data={"importing": False})
        self.write_meta(itype, file_path, meta)

    def upload_dir(self, path, itype, check=None, filename=None):
        dir_path = self.type_dir(itype)
        pathlib.Path(dir_path).mkdir(parents=True, exist_ok=True)
        shutil.move(path, join_path(dir_path, os.path.basename(filename)))

        meta = self.get_meta(itype, filename)
        if check:
            meta["check"] = check
        elif "check" in meta:
            del meta["check"]
        mp = self.dir_meta(itype)
        if not os.path.exists(mp):
            self.write_meta(itype, data={"importing": False})
        self.write_meta(itype, filename, meta)

    def delete(self, name, itype):
        file_path = self.file_path(itype, name)
        if os.path.exists(file_path):
            if os.path.isdir(file_path):
                shutil.rmtree(file_path)
            else:
                os.remove(file_path)
        meta = self.meta_path(itype, name)
        if os.path.exists(meta):
            os.remove(meta)

    def _get_files(self, itype: str | None, *, meta_only=False) -> Iterator[tuple[str, str, str | None]]:
        """
        Args:
            * meta_only: also includes metadata files (not only)
        Returns iterator of
            * directory full path
            * filename
            * full path or None for metadata files
        """
        ud = self.user_dir
        if os.path.exists(ud):
            for d in os.listdir(ud):
                type_dir = join_path(ud, d)
                if itype and d != itype:
                    continue
                files = set()
                meta = set()
                for fn in os.listdir(type_dir):
                    fpath = join_path(type_dir, fn)
                    # if os.path.isdir(fpath):
                    #     for nfn in os.listdir(fpath):
                    #         yield d, nfn, join_paths(fpath, nfn)
                    #     continue
                    fne, ext = os.path.splitext(fn)
                    if fne == "__meta":
                        continue
                    if ext == ".json":
                        meta.add(fne)
                        continue
                    files.add(fn)
                    yield d, fn, fpath
                if meta_only:
                    for m in meta - files:
                        yield d, m, None

    def get_files(self, itype: str | None) -> Iterator[tuple[str, str]]:
        for _, fn, fp in self._get_files(itype):
            assert fp is not None, "should be None only for metadata files"
            yield fn, fp

    def get_all(self, itype: str | None = None, file_only: bool = False, meta_only: bool = False):
        files = defaultdict(list)
        for t, f, fp in self._get_files(itype, meta_only=meta_only):
            meta = self.get_meta(t, f)
            content_type = None
            if "content_type" in meta:
                content_type = meta["content_type"]
            elif fp:
                content_type, _ = mimetypes.guess_type(fp)
            files[t].append({
                "filename": f,
                "props": {
                    "type": content_type,
                },
                "meta": meta,
            })
        return files

    def clean_archive(self, d, keep):
        """
        If only some of the files in archive were used, remove the rest
        """
        for i in os.listdir(d):
            p = join_path(d, i)
            if os.path.isdir(p):
                self.clean_archive(p, keep)
            elif os.path.isfile(p) and i not in keep:
                os.remove(p)

    def complete(self, itype, files):
        res_dir = self.finished_dir(itype)
        if not os.path.exists(res_dir):
            pathlib.Path(res_dir).mkdir(parents=True, exist_ok=True)
        for f, res in files:
            fp = self.file_path(itype, f)
            archive_used = None
            trash = False
            if isinstance(res, dict):
                trash = res.get("trash") or False
                if "archive_file_used" in res:
                    archive_used = res["archive_file_used"]
            if os.path.isdir(fp) and archive_used:
                self.clean_archive(fp, archive_used)
            if trash:
                shutil.rmtree(join_path(self.type_dir(itype), f))
            else:
                np = join_path(res_dir, f)
                os.rename(fp, np)
            meta = self.get_meta(itype, f)
            meta["import"] = res
            self.write_meta(itype, f, meta)
            os.rename(
                self.meta_path(itype, f),
                join_path(res_dir, self.meta_file(f))
            )


class Progress:
    """
    Display some nice progress bar in console
    Combined solution of:
    https://stackoverflow.com/questions/3173320/text-progress-bar-in-terminal-with-block-characters
    and
    https://stackoverflow.com/questions/6840420/rewrite-multiple-lines-in-the-console
    """

    def __init__(self, decimals=1, length=None, prefix="", suffix="", fill='█'):
        self.scr = curses.initscr()
        self.decimals = decimals
        if length is None:
            size = shutil.get_terminal_size((100, 10))
            length = size.columns - 10
        self.length = length
        self.prefix = prefix
        self.suffix = suffix
        self.fill = fill

    def __enter__(self):
        curses.noecho()
        curses.cbreak()
        return self

    def __exit__(self, type, value, traceback):
        curses.echo()
        curses.nocbreak()
        curses.endwin()

    @staticmethod
    def detail_list(details):
        if isinstance(details, str):
            details = details.split("\n")
        return details

    def progress(self, label, details="", current=None, total=None, clear=True):
        # print(details)
        i = 0
        if clear:
            self.scr.erase()
        self.scr.addstr(i, 0, label)
        i += 1
        if total is not None:
            percent = (f"{{0:.{self.decimals}f}}").format(100 * (current / total))
            filled_length = self.length * (current or 0) // total
            pbar = f"{self.fill * filled_length}{'-' * (self.length - filled_length)}"
            self.scr.addstr(i, 0, f'{self.prefix} |{pbar}| {percent}% {self.suffix}')
            i += 1
        if details:
            for d in self.detail_list(details):
                self.scr.addstr(i, 0, d)
                i += 1
        self.scr.refresh()


def comma_splitter(tag_string):
    return [t.strip() for t in tag_string.split(',') if t.strip()]


def tag_update(queryset, tag, add=True):
    pks = {q.pk for q in queryset}
    Model = queryset.model
    ct = ct_models.ContentType.objects.get_for_model(Model)
    if not add:
        tg_models.TaggedItem.objects.filter(
            tag__name__iexact=tag, content_type=ct, object_id__in=pks
        ).delete()
        return

    tag, _ = tg_models.Tag.objects.get_or_create(name__iexact=tag, defaults={"name": tag})
    tagged = set(tg_models.TaggedItem.objects.filter(
        tag=tag, object_id__in=pks, content_type=ct
    ).values_list("object_id", flat=True))
    bulk = []
    for pk in pks - tagged:
        bulk.append(tg_models.TaggedItem(tag=tag, content_type=ct, object_id=pk))
    if bulk:
        tg_models.TaggedItem.objects.bulk_create(bulk, batch_size=1000)


def iter_queryset(qs, batch_size=1000):
    count = qs.count()
    batches = math.ceil(count / batch_size)
    ids = set()
    qs = qs.order_by("pk")
    for b in range(batches):
        start = b * batch_size
        for obj in qs[start:start + batch_size]:
            if obj[0] in ids:
                logger.warning("d'oh")
            ids.add(obj[0])
            yield obj


def iter_csv_or_excel(of, type="text/csv", csv_detect_dialect=False, header=True):
    excel_ct = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    if type == "excel":
        type = excel_ct
    if type == "text/csv":
        try:
            if isinstance(of, io.StringIO):
                sio = of
            else:
                res = from_bytes(of.read()).best()
                sio = io.StringIO(str(res))
            params = {}
            if csv_detect_dialect:
                try:
                    dialect = csv.Sniffer().sniff(sio.getvalue(), delimiters=",;\t")
                except Exception:
                    logger.warning(
                        "CSV sniffer failed for %s, using basic dialect", getattr(of, "name", "?"),
                        exc_info=True
                    )
                    csv.register_dialect(
                        "basic", delimiter=",", quotechar='"', lineterminator="\n"
                    )
                    dialect = "basic"
                params["dialect"] = dialect
            # print(sio.getvalue())
            # if getattr(of, 'encoding', None) != 'UTF-8':
            #     of = codecs.iterdecode(of, 'utf-8')
            #     # reader = InsensitiveDictReader(of)
            if header:
                reader = csv.DictReader(sio, **params)
                for row in reader:
                    # excplicitely strip column
                    sr = {}
                    for k, v in row.items():
                        sr[k.strip()] = v.strip()
                    yield sr
            else:
                reader = csv.reader(sio, **params)
                for row in reader:
                    yield row

        except UnicodeDecodeError as e:
            raise Exception("Error reading CSV file") from e
    elif type == excel_ct:
        xl_file = pandas.ExcelFile(of, engine="openpyxl")
        if header:
            df = xl_file.parse(xl_file.sheet_names[0])
            for _, row in df.iterrows():
                # excplicitely strip column
                sr = {}
                for k, v in row.items():
                    sr[k.strip()] = v.strip() if isinstance(v, str) else v
                yield sr
        else:
            sheet = xl_file.book.get_sheet_by_name(xl_file.sheet_names[0])
            for row in sheet.iter_rows():
                yield [r.value for r in row]
    else:
        raise ValueError(f"Unsupported content type: {type}")


# https://www.djangotricks.com/tricks/Jw4jNwFziSXD/

RANGE_RE = re.compile(r"bytes\s*=\s*(\d+)\s*-\s*(\d*)", re.I)


def file_iterator(file_path, chunk_size=8192, offset=0, length=None):
    with open(file_path, "rb") as f:
        f.seek(offset, os.SEEK_SET)
        remaining = length
        while True:
            bytes_length = (
                chunk_size
                if remaining is None
                else min(remaining, chunk_size)
            )
            data = f.read(bytes_length)
            if not data:
                break
            if remaining:
                remaining -= len(data)
            yield data


def stream_returned_file(path, abs_path, request, content_type):
    if not getattr(settings, "DEBUG", False) and not os.path.isabs(path):
        response = HttpResponse(content_type=content_type)
        response["X-Accel-Redirect"] = f"/media-secure/{path}"
        return response
    # path = str(settings.BASE_DIR / "data" / "earth.mp4")
    # content_type = "video/mp4"
    if not os.path.exists(abs_path):
        raise Http404("File not found")

    range_header = request.META.get("HTTP_RANGE", "").strip()
    range_match = RANGE_RE.match(range_header)
    size = os.path.getsize(abs_path)

    if range_match:
        first_byte, last_byte = range_match.groups()
        first_byte = int(first_byte) if first_byte else 0
        last_byte = (
            first_byte + 1024 * 1024 * 8
        )  # The max volume of the response body is 8M per piece
        if last_byte >= size:
            last_byte = size - 1
        length = last_byte - first_byte + 1
        response = StreamingHttpResponse(
            file_iterator(abs_path, offset=first_byte, length=length),
            status=206,
            content_type=content_type,
        )
        response["Content-Range"] = f"bytes {first_byte}-{last_byte}/{size}"
        response["Content-Length"] = length

    else:
        response = FileResponse(
            open(abs_path, "rb"),  # noqa: SIM115 (closed by streaming response)
            content_type=content_type
        )
    response["Accept-Ranges"] = "bytes"
    return response


_safe_inline_mime_types = {
 # hope that the JavaScript in PDFs actually can't do any IO
 'application/pdf',
 'audio/3gpp',
 'audio/3gpp2',
 'audio/aac',
 'audio/midi',
 'audio/mpeg',
 'audio/ogg',
 'audio/wav',
 'audio/webm',
 'audio/x-midi',
 'image/apng',
 'image/avif',
 'image/bmp',
 'image/gif',
 'image/jpeg',
 'image/jxl',
 'image/png',
 'image/tiff',
 'image/vnd.microsoft.icon',
 'image/webp',
 'text/csv',
 'text/plain',
 'video/3gpp',
 'video/3gpp2',
 'video/mp4',
 'video/mpeg',
 'video/ogg',
 'video/x-msvideo'}


def _svg_image_wrapper(req, img_path: str, file_name: str):
    """
    Simple HTML page containing SVG image.
    Browsers then block JS and foreignObjects are not interactive
    """

    with open(img_path, 'rb') as file:
        content = file.read()

    data_uri = "data:image/svg+xml;base64," + base64.b64encode(content).decode()
    return render(
        req, "svg_image.html",
        context={"img_src": data_uri, "title": f"SVG image {file_name}"}
    )


def maybe_safe_return_file(
    file_path: str, content_type: str, request: HttpRequest, download: bool,
    file_name: str, *, is_absolute_path=False
) -> HttpResponseBase:
    """
    returns a user-supplied attachment while trying to prevent script injection attacks.
    """
    sec_fetch_dest = request.headers.get("Sec-Fetch-Dest")
    sec_fetch_mode = request.headers.get("Sec-Fetch-Mode")
    sec_fetch_site = request.headers.get("Sec-Fetch-Site")

    if is_absolute_path:
        abs_path = file_path
    else:
        assert not os.path.isabs(file_path), "use the is_absolute_path if you are sure"
        abs_path = join_path(settings.MEDIA_ROOT, file_path)

    # disable cross-origin sharing (navigate is OK, that's a link click)
    if (
        sec_fetch_site not in {None, "same-origin", "none"} and sec_fetch_mode != "navigate"
    ):
        return HttpResponse(b"Cross-origin requests not allowed", status=400)

    # any kind of script -> no, thanks
    if sec_fetch_dest in {
        "audioworklet", "font", "manifest", "paintworklet", "script", "serviceworker",
        "sharedworker", "style", "webidentity", "worker", "xslt"
    }:
        return HttpResponse(b"This is attachment, not a script", status=400)

    csp = [
        "default-src 'none'",
        "style-src 'unsafe-inline'",
        "img-src 'self' data:",
        "form-action 'none'",
        "child-src 'none'",
        "upgrade-insecure-requests",
        "sandbox",
    ]

    if content_type == "image/svg+xml" and not download:
        if sec_fetch_dest == "document":
            # when loaded as top-level document, SVG supports JS and can contain
            # any interactive HTML through foreignObject
            # so we make a HTML page with img tag to make the SVG static
            res = _svg_image_wrapper(request, abs_path, file_name)
        else:
            res = stream_returned_file(
                file_path, abs_path, request, content_type
                if sec_fetch_dest == 'image'
                else 'application/octet-stream'
            )
    elif sec_fetch_dest == "iframe" and content_type == "text/html":
        # most sketchy part: we allow HTML in a same-site iframe, but apply
        # CSP sandboxing restrictions
        # the iframe itself is sandboxed, so we can allow inlined scripts
        # * all third-party requests are still disabled to avoid data exfiltration
        # * it is not possible to craft a link to the RecordFile component, making it
        # less useful for phishing
        # * browsers will not pre-fill passwords in sandboxed iframes
        # * while we could allow requests to 3rd party CDNs, it's better to force users
        #   to self-contain all assets for archival purposes (like we do in notebook content)
        res = stream_returned_file(file_path, abs_path, request, content_type)
        csp.append("script-src 'unsafe-inline' 'unsafe-eval'")
        csp.remove("sandbox")
        csp.append("sandbox allow-scripts")
    elif content_type in _safe_inline_mime_types:
        # probably safe to display to the user directory
        res = stream_returned_file(file_path, abs_path, request, content_type)
    else:
        # otherwise force download
        res = stream_returned_file(file_path, abs_path, request, 'application/octet-stream')
        download = True

    res["Content-Disposition"] = content_disposition_header(download, file_name) or ""
    res["X-Content-Type-Options"] = "nosniff"
    res["X-Frame-Options"] = "SAMEORIGIN"  # PDF preview
    # Allowed: * inline CSS (for SVGs, HTML coantent type is disallowed anyway)
    #          * our images, no 3rd party request can be made
    #             - Together with upgrade-insecure-requests,
    #               it should be impossible to smuggle any info out
    # Sandbox among other things prevents sessions cookies being used in the page requests
    res['Content-Security-Policy'] = ";".join(csp)
    return res


bool_map = {"true": True, "false": False, "1": True, "0": False}
pagination_defaults = {
    "page": (1, int),
    "onPage": (15, int),
    "sortBy": (None, str),
    "desc": (False, lambda x: bool_map.get(x, False))
}


def browse_model(queryset, search_fields, q=None, pagination_params=None):
    """
        @queryset: QuerySet to browse
        @search_fields: list of fields or tuples (field, mode) to search
            (default mode is __icontains)
        @q: str saarch query
        @pagination_params: dict-like object (e.g. request.GET) containing pagination parameters:
            page, onPage, sortBy, desc
    """
    pagination = None
    if pagination_params:
        pagination = {k: v for k, (v, _) in pagination_defaults.items()}
        for pn, (_, pt) in pagination_defaults.items():
            try:
                val = pagination_params.get(pn)
                if val is not None:
                    pagination[pn] = pt(val)
            except ValueError:
                pass

    if q:
        for qs in re.split(r"\s+", q):
            orQ = None
            for f in search_fields:
                if isinstance(f, tuple):
                    fn, mode = f
                else:
                    fn = f
                    mode = "__icontains"
                oQ = models.Q(**{f"{fn}{mode}": qs})
                if orQ is None:
                    orQ = oQ
                else:
                    orQ |= oQ
            queryset = queryset.filter(orQ)
    count = queryset.count()
    if pagination is not None and pagination["sortBy"]:
        if pagination["sortBy"]:
            queryset = queryset.order_by(
                f"{'-' if pagination['desc'] else ''}{pagination['sortBy']}"
            )
        page = pagination["page"]
        on_page = pagination["onPage"]
        if on_page > 0:
            queryset = queryset[
                (page - 1) * on_page:(page - 1) * on_page + on_page
            ]
    return queryset, count


def get_number(val, type=float):
    try:
        if val is None or val == "":
            return None
        val = type(val)
        if math.isnan(val):
            return None
        return val
    except (TypeError, ValueError):
        return None


def build_absolute_url(name, *args, **kwargs):
    """
    Heavily relies on having correct domain in ALLOWED_HOSTS settings
    at first index, but don't require request to work
    """
    path = reverse(name, args=args, kwargs=kwargs)
    req = get_current_request()
    if req:
        return req.build_absolute_uri(path)
    dd = getattr(settings, "DEFAULT_DOMAIN", None)
    if dd:
        return f"{dd.strip('/')}/{path}"
    ah = settings.ALLOWED_HOSTS
    protocol = getattr(settings, "PROTOCOL", None)
    local = not ah or ah[0] in {"127.0.0.1", "localhost"}
    if protocol is None:
        if local:
            protocol = "http"
        else:
            protocol = "https"
    port = getattr(settings, "PORT", None) or "8000" if local else ""
    domain = ah[0] if ah else "127.0.0.1"
    return (
        f"{protocol}://{domain}{f':{port}' if port else ''}"
        f"{path}"
    )


def replace_all_records(
    model: type[models.Model], records: Iterable[models.Model], *, batch_size: int | None = None
) -> None:
    with transaction.atomic():
        model.objects.all().delete()
        model.objects.bulk_create(records, batch_size=batch_size)

class RawCheckCondition(RawSQL):
    """Allows using RawSQL in conditionals such as check constraint."""

    conditional = True

    def __init__(self, expr: str, params: Sequence = ()):
        super().__init__(expr, params, output_field=models.BooleanField())

def fail_if_none[T](x: T | None, msg: Any = None) -> T:
    """Helper to get rid of 'Object of class `NoneType` has no attribute `xyz`' type errors."""
    if x is None:
        raise AssertionError(f"unexpected None: {msg}" if msg is not None else "unexpected None")
    return x

def partition[T](xs: Iterable[T], f: Callable[[T], bool]) -> tuple[list[T], list[T]]:
    yes, no = [], []
    for x in xs:
        if f(x):
            yes.append(x)
        else:
            no.append(x)
    return yes, no
