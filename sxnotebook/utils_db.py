from typing import Literal, overload, Iterable, BinaryIO, TypedDict
import logging
import re
import uuid
import hashlib
import os
from collections import defaultdict
import io
from urllib.parse import urlparse
import base64
import json
import magic
import bs4

from django.http import Http404, HttpRequest
from django.db.models import Q, QuerySet, Count, F
from django.utils import timezone
# from django.contrib.messages import success, warning
from django.core.files import File
from django.core.exceptions import PermissionDenied, BadRequest
from django.core.files.uploadedfile import UploadedFile
from django.urls import reverse, resolve
from django.contrib.postgres.search import SearchQuery

from django_utils.db import query_to_dicts
# from mptt.utils import drilldown_tree_for_node

from screenx import protected_http_client
from screenx import html_sanitization
from screenx.models import UserToGroup, Project, ProjectRole, User
from screenx import utils_fulltext
from screenx.file_utils import join_path
from screenx.utils import ArrayToString

from . import models
from .utils import create_thumbnails, MHTMLParser, Html2Fragment

logger = logging.getLogger(__name__)


@overload
def get_project_collection(
    kwargs: dict, *, allow_template: Literal[False]
) -> tuple[Project, models.Collection]: pass

@overload
def get_project_collection(
    kwargs: dict, *, allow_template: bool = True
) -> tuple[Project, models.Collection] | tuple[None, None]: pass


def get_project_collection(kwargs: dict, *, allow_template: bool = True):
    try:
        if kwargs.get("template", False):
            if not allow_template:
                raise BadRequest("'template' records not allowed in this endpoint")
            return None, None
        proj = Project.objects.get(pk=kwargs["project"])
        collection = None
        if "collection" in kwargs and kwargs["collection"]:
            collection = models.Collection.objects.get(
                pk=kwargs["collection"], project=proj
            )
        elif "collection-slug" in kwargs:
            collection = models.Collection.objects.get(
                slug=kwargs["collection-slug"], project=proj
            )
        else:
            try:
                collection = models.Collection.objects.get(
                    project=proj, level=0
                )
            except models.Collection.DoesNotExist:
                collection = models.Collection.objects.create(
                    project=proj, name=get_root_collection_name(proj.pk)
                )
        return proj, collection
    except (Project.DoesNotExist, models.Collection.DoesNotExist, ValueError) as exc:
        raise Http404 from exc


def get_root_collection_name(proj_pk: int):
    return f"ROOT PROJECT {proj_pk}"


def project_permissions(user: User, project: Project):
    contributor = False
    supervisor = UserToGroup.objects.filter(
        usergroup__in=project.user_groups.all(),
        head=True, user=user
    ).count() > 0
    if not supervisor:
        roles = ProjectRole.Roles
        for role in ProjectRole.objects.filter(
            project=project, user=user
        ).values_list("role", flat=True):
            rv = roles(role)
            if rv is roles.supervisor:
                supervisor = True
            elif rv in (roles.researcher, roles.owner):
                contributor = True
    return contributor or supervisor, supervisor


def perm_check(user: User, project: Project, ptype="contributor"):
    if not project_permissions(user, project)[1 if ptype == "supervisor" else 0]:
        raise PermissionDenied()


# def is_project_supervisor(user, project):
#     return models.ProjectRole.objects.filter(
#         project=project, role=models.ProjectRole.Roles.supervisor, user=user
#     ).count() > 0


# def is_contributor(user, project):
#     return models.ProjectRole.objects.filter(
#         project=project, role=models.ProjectRole.Roles.screener, user=user
#     ).count() > 0


def clean_files(ids: Iterable[int]):
    """Check files from list, if they have no reference, delete them"""
    to_del = set()
    rv2f = models.RecordVersion.files.through
    for d in ids:
        if rv2f.objects.filter(recordfile__pk=d).count() == 0:
            to_del.add(d)
    if to_del:
        # print(f"DELETED {to_del}")
        del_objs = models.RecordFile.objects.filter(pk__in=to_del)
        del_paths = [(do.pk, do.file.path) for do in del_objs]
        del_objs.delete()
        for pk, dp in del_paths:
            pth, _ = os.path.split(dp)
            for f in os.listdir(pth):
                if f.startswith(pk):
                    os.remove(join_path(pth, f))


def search_project(project: Project, query: str, contributor=False):  # , collection=None):
    qs = models.RecordVersion.objects.filter(concept=False, latest=True, record__project=project)
    if not contributor:
        qs = qs.filter(record__deleted__isnull=True)

    return _search_records(qs, query, autocomplete=True)


def search_all(query: str, *,
               limit: int = 50,
               autocomplete: bool = False,
               include_stats: bool = False,
               filter_projects: Iterable[int] = (),
               filter_tags: Iterable[str] = (),
               filter_collections: Iterable[int] = (),
               filter_users: Iterable[int] = (),
):
    # TODO: mitigate timing based side channel
    #       i.e. adding rate limit + rounding time to 100 ms should be enough
    if autocomplete and include_stats:
        raise NotImplementedError

    visible_projects = set(Project.objects.all().values_list("id", flat=True))
    if filter_projects:
        filter_projects = set(filter_projects)
        visible_projects = set(visible_projects)
        if not visible_projects.issuperset(filter_projects):
            raise PermissionDenied()
        # visible_projects = set(visible_projects) & filter_projects
    qs = models.RecordVersion.objects.filter(concept=False,
                                             latest=True,
                                             record__deleted__isnull=True,
                                             record__project__in=visible_projects)
    stats = _search_stats(qs, query) if include_stats else None
    if filter_projects:
        qs = qs.filter(record__project_id__in=filter_projects)
    if filter_tags:
        qs = qs.filter(tags__name__in=filter_tags)
    if filter_collections:
        qs = qs.filter(record__collection_id__in=filter_collections)
    if filter_users:
        qs = qs.filter(user_id__in=filter_users)

    results = _search_records(qs, query, limit=limit, autocomplete=autocomplete)

    preview_results_count = (
        qs.filter(tsvector=utils_fulltext.create_query(query)).count()
        if autocomplete else None
    )

    return {
        "result": results,
        "stats":  stats,
        "expected_result_count": preview_results_count
    }


def _search_records(qs: QuerySet[models.RecordVersion], query: str,
                    limit: int = 50,
                    autocomplete: bool = False,
):
    # TODO: do want to search non-latest?
    # then add WHERE 1 = rank() OVER (PARTITION BY record_id ORDER BY created)
    squery = utils_fulltext.create_query(query, autocomplete=autocomplete)

    qs = (
        qs.annotate(
            ftsearch_rank=utils_fulltext.rank(F('tsvector'), squery),
            #                                 ^^^^^^^^^^^^^
            # must be wrapped in F, otherwise Django converts it to text and back
            # which subtly breaks the ranking

            matches_exactly=Q(label__icontains=query) | Q(plaintext__icontains=query),
            ftsearch_hl_plaintext=utils_fulltext.headline('plaintext', squery),
            ftsearch_hl_label=utils_fulltext.headline('label', squery),
            ftsearch_hl_tags=utils_fulltext.headline(ArrayToString('tag_names', '; '), squery),
        ).filter(
            tsvector=squery
        ).order_by("-matches_exactly", "-ftsearch_rank")
        [:limit]
    ).values_list(
        "pk", "record_id", "latest", "label", "created",
        "record__created", "record__collection_id", "record__collection__name", "record__deleted",
        "record__project_id", "record__project__name",
        "user_id", "record__user_id", "signed_time", "signed_by_id",
        "tag_names",
        "ftsearch_rank", "ftsearch_hl_plaintext", "ftsearch_hl_label", "ftsearch_hl_tags"
    )
    res_list, pk_set = [], set()
    for row in qs:
        (
            pk, rec, latest, lbl, cr, rcr, col, col_name, dlt,
            proj_id, proj_name, user_id, author_user_id, signed_time, signed_by,
            tag_names, rank, hl_pt, _hl_lbl, hl_tags
        ) = row
        if pk in pk_set:
            continue
        pk_set.add(pk)

        def user_name(fn, ln, un):
            return f"{fn} {ln}".strip() or un if un else None

        res_list.append({
            "label": lbl,
            "rec_id": rec,
            "collection_id": col,
            "collection_name": col_name,
            "version_id": pk,
            "ranking_score": rank,
            "matches": [
                fr.asdict()
                for fr in utils_fulltext.merge_headlines(hl_pt, hl_tags)
            ],
            "latest": latest,
            "created": cr.isoformat(),
            "record_created": rcr.isoformat(),
            "deleted": dlt,
            "project_id": proj_id,
            "project_name": proj_name,
            "user_id": user_id,
            "author_user_id": author_user_id,
            "signed_time": signed_time.isoformat() if signed_time else None,
            "signed_by": signed_by,
            "tags": tag_names or [],
        })

    return res_list


def _search_stats(qs: QuerySet[models.RecordVersion], query: str):
    squery = SearchQuery(query, search_type="websearch", config=utils_fulltext.LANGUAGE)
    qs = qs.filter(tsvector=squery)

    def dict_helper(names: tuple[str, ...], iter: Iterable):
        return [
            dict(zip(names, row, strict=True))
            for row in iter
        ]

    projects = dict_helper(("id", "name", "parent_id", "parent_name", "count"),
        qs.values_list(
            "record__project_id", "record__project__name",
            "record__project__project_parent_id", "record__project__project_parent__name"
        )
          .annotate(c=Count(1))
    )

    collections = dict_helper(("id", "name", "project_id", "count"),
        qs.values_list("record__collection_id", "record__collection__name", "record__project_id")
          .filter(record__collection_id__isnull=False)
          .annotate(c=Count(1))
    )

    tags = dict_helper(("id", "name", "count"),
        qs.values_list("tags__id", "tags__name")
          .filter(tags__id__isnull=False)
          .annotate(c=Count(1))
    )

    users = dict_helper(("id", "username", "first_name", "last_name", "count"),
        qs.values_list("user_id", "user__username", "user__first_name", "user__last_name")
          .annotate(c=Count(1))
    )

    return {
        "projects": projects,
        "collections": collections,
        "tags": tags,
        "users": users
    }


def get_unsigned(project: Project, collection: models.Collection, current_coll: bool = False):
    qs = models.RecordVersion.objects.filter(
        latest=True,
        concept=False,
        record__project=project,
        signed_time__isnull=True
    )
    if collection:
        if current_coll:
            qs = qs.filter(record__collection=collection)
        else:
            qs = qs.filter(record__collection__in=[
                collection.pk,
                *collection.get_descendants().values_list("pk", flat=True)
            ])
    else:
        if current_coll:
            qs = qs.filter(record__collection__isnull=True)
    return qs


def sign_records(project: Project, collection: models.Collection, request: HttpRequest,
                 recid: int, current_coll=False):
    if recid < 0:
        recs = get_unsigned(project, collection, current_coll)
        count = recs.count()
        if count > 0:
            recs.update(signed_time=timezone.now(), signed_by=request.user)
            # success(request, f"Signed {count} record(s)")
        # else:
            # warning(request, "Nothing to sign")
        # return JsonResponse({"status": True, "reload": True})
        return None, count

    else:
        rec = models.RecordVersion.objects.get(latest=True, record_id=recid)
        rec.signed_time = timezone.now()
        rec.signed_by = request.user
        rec.save()
        return rec, 1


def get_collections(project: Project):
    assert isinstance(project, Project)
    res = []
    try:
        root_coll = models.Collection.objects.get(project=project, level=0)
        res = [root_coll, *root_coll.get_descendants()]
    except models.Collection.DoesNotExist:
        pass
    # colls = models.Collection.objects.filter(project=project)
    # # print(colls)
    # if all_collections or (colls.count() <= 30 and all_collections is not False):
    #     res = list(colls)
    # else:
    #     res = []
    #     if collection:
    #         res.append(collection)
    #         if collection.parent_id:
    #             res.extend(collection.get_siblings())
    #         else:
    #             res.extend(
    #                 models.Collection.objects.filter(
    #                     project=project, parent_id__isnull=True
    #                 ).exclude(pk=collection.pk)
    #             )

    #         current = collection
    #         while not current.is_root_node():
    #             parent = current.parent
    #             res.append(parent)
    #             res.extend(parent.get_siblings())
    #             current = parent
    #     else:
    #         res.extend(models.Collection.objects.filter(project=project, parent__isnull=True))
    # res.sort(key=lambda r: r.pk)
    return res


def project_signed(project: Project | None):
    signed = models.RecordVersion.objects.filter(
        record__project=project, signed_time__isnull=False
    ).order_by("-signed_time").values_list("signed_time", flat=True)[:1]
    return signed[0] if len(signed) else None


def project_last_rec(project: Project | None):
    latest_rec_date = models.RecordVersion.objects.filter(
        record__project=project, latest=True
    ).order_by("-created").values_list("created", flat=True)[:1]
    return latest_rec_date[0] if len(latest_rec_date) else None


def save_file(f: BinaryIO | UploadedFile, name: str, record=None, concept=None) -> models.RecordFile:
    fid = str(uuid.uuid4())
    while models.RecordFile.objects.filter(id=fid).count() > 0:
        fid = str(uuid.uuid4())
    md5 = hashlib.md5(f.read()).hexdigest()
    ct = getattr(f, "content_type", None)
    if not ct or ct == "application/octet-stream":
        f.seek(0)
        ct = magic.from_buffer(f.read(), mime=True)
    fltr = {}
    if record:
        fltr["recordversion__record"] = record
    elif concept:
        fltr["recordversion"] = concept
    rfs = models.RecordFile.objects.filter(md5hash=md5, **fltr).order_by("created")
    if rfs.count():
        rf = rfs[0]
    else:
        f.seek(0)
        rf = models.RecordFile(
            id=fid,
            file=File(f, name),
            name=os.path.basename(name),
            type=ct,
            md5hash=md5,
        )
        rf.save()
        jsd = None
        if hasattr(f, "json_data"):
            jsd = f.json_data
        create_thumbnails(rf, jsd)

    return rf


def set_files(rv: models.RecordVersion, file_ids: Iterable[int]):
    # files = data.getlist("file")
    # for f in extra:
    #     files.append(f.pk)
    rv2f = models.RecordVersion.files.through
    old_files = set(rv2f.objects.filter(
        recordversion=rv
    ).values_list("recordfile__pk", flat=True))
    fobjs = []
    if file_ids:
        fobjs = models.RecordFile.objects.filter(id__in=file_ids)
    rv.files.set(fobjs)
    deleted = old_files - set(file_ids)
    clean_files(deleted)


class ImportMHTML:

    def __init__(self, of):
        parser = MHTMLParser(of)
        self.soup = bs4.BeautifulSoup(
            parser.parts[0]["body"].decode('utf-8'),
            features="lxml"
        )
        # self.html = parser.parts[0]["body"].decode('utf-8')
        files = defaultdict(list)
        for f in parser.parts[1:]:
            loc = f["headers"][b"Content-Location"]
            fn = os.path.split(loc)[1].decode("utf-8")
            files[fn].append(f)
        self.files = files
        self.path2file = {}
        self.src2file = {}

    def sub_srcs(self, soup, direct_upload=True):
        files_list = {}  # 'ordered set'
        srcs = set()
        for img in soup.find_all("img"):
            src = img.get("src")
            if src:
                srcs.add(src)
        for src in srcs:
            fname = os.path.split(src)[1]
            if fname in self.files:
                fls = self.files[fname]
                if len(fls) == 1:
                    f = fls[0]
                else:
                    raise Exception("oh")
                loc = f["headers"][b"Content-Location"]
                rf = self.path2file.get(loc)
                if rf is None:
                    fio = io.BytesIO(f["body"])
                    _name = loc.decode("utf-8")
                    fio.content_type = f["headers"][b"Content-Type"].decode("utf-8")
                    if direct_upload:
                        # TODO: use name variable? this will always crash, right?
                        rf = save_file(fio, fio.name)
                    else:
                        ftype = getattr(fio, "content_type") or "application/octet-stream"
                        ff = models.RecordFile(
                            file=fio,
                            type=ftype
                        )
                        rf = {
                            "loc": loc,
                            "file": fio,
                            "name": os.path.split(loc)[-1].decode("utf-8"),
                            "type": ftype,
                            "thumbnails": create_thumbnails(ff, save=False)
                        }
                    self.path2file[loc] = rf

                self.src2file[src] = rf
                if (rf.pk if direct_upload else rf["loc"]) not in files_list:
                    files_list[rf.pk if direct_upload else rf["loc"]] = rf
        for img in soup.find_all("img"):
            src = img.get("src")
            if src in self.src2file:
                rf = self.src2file[src]
                if direct_upload:
                    img.attrs["src"] = reverse("notebook:get-file", args=[rf.pk])
                else:
                    img.attrs["src"] = f"./files/{rf['name']}"
                img.attrs["loading"] = "lazy"
                # srcs.add(src)
        return soup, list(files_list.values())
        # return "".join(str(t) for t in soup.find("body").contents), list(files_list.values())

    def import_all(self):
        # soup = bs4.BeautifulSoup(self.html, features="lxml")
        body = self.soup.find("body")
        res, files = self.sub_srcs(body)
        res = "".join(str(t) for t in self.soup.find("body").contents)
        return res, files


ELEMENT_WHITELIST = {
    "div": None,
    "br": None,
    "p": None,
    "sub": None,
    "img": {"attrs": {"src", "width", "height", "alt"}},
    "sup": None,
    "strong": None,
    "b": None,
    "em": None,
    "u": None,
    "a": {"attrs": {"href"}},
    "s": None,
    "span": None,
    "ul": None,
    "li": None,
    "ol": None,
    "dl": None,
    "dt": None,
    "dd": None,
    "blockquote": None,
    "h1": None,
    "h2": None,
    "h3": None,
    "h4": None,
    "h5": None,
    "h6": None,
    "hr": None,
    "table": {"attrs": {"data-table-sort", "border"}},
    "tbody": None,
    "thead": None,
    "tr": None,
    "td": {"attrs": {"colspan", "rowspan"}},
    "th": {"attrs": {"colspan", "rowspan"}},
    "code": None,
    "source": {"attrs": {"src", "type"}},
    "video": {"attrs": {"src", "controls", "width", "height"}},
    "audio": {"attrs": {"src", "controls"}},
    "pre": None,
    "details": None,
    "summary": None,
    "caption": None,
    "figure": None,
    "figcaption": None,
    "font": None,
    "nav": {"convert": "div"},
    "main": {"convert": "div"},
    "aside": {"convert": "div"},
    "article": {"convert": "div"},
    "header": {"convert": "div"},
    "section": {"convert": "div"},
}


class SanitizeHtmlResultDict(TypedDict):
    html: str
    files: list[models.RecordFile] | list[tuple[BinaryIO | None, bs4.Tag]]
    warnings: list[str]


def sanitize_html(
    req: HttpRequest, html: str, strip_styles=False, upload_images=True
) -> SanitizeHtmlResultDict:

    soup = bs4.BeautifulSoup(html, features="html.parser")

    if soup.body:
        htf = Html2Fragment(soup)
        soup = htf.get_fragment()

    style_attrs = {"style", "bgcolor", "fontcolor", "color", "class"}

    to_decompose = []

    def _strip_attributes(elements):
        for e in elements:
            if not isinstance(e, bs4.Tag):
                continue
            if e.name not in ELEMENT_WHITELIST:
                to_decompose.append(e)
                continue
            to_del = set()
            el = ELEMENT_WHITELIST[e.name]
            allowed_attrs = {*(el["attrs"] if el and "attrs" in el else set())}
            if not strip_styles:
                allowed_attrs.update(style_attrs)
            if el and "convert" in el:
                e.name = el["convert"]
            for attr in e.attrs.keys():
                if attr not in allowed_attrs:
                    to_del.add(attr)
            for td in to_del:
                del e.attrs[td]
            _strip_attributes(e.children)
    _strip_attributes(soup.children)
    for td in to_decompose:
        td.decompose()
    img_upload: list[tuple[BinaryIO | None, bs4.Tag]] = []

    # if not req:
    #     print(
    #         "WARNING: sanitizing without request object, will not recognize local src. "
    #         "Should happen only in CLI"
    #     )
    warnings = []
    for img in soup.find_all("img"):
        assert isinstance(img, bs4.Tag)
        # local_uri = req.build_absolue_uri("/")
        # if src.startswith(local_uri):
        src = img.attrs["src"]
        assert isinstance(src, str)
        # name = img.attrs.get("src")
        if "srcset" in img.attrs:
            del img.attrs["srcset"]
        if src.startswith("data:"):  # data src: decode
            match = re.match(r"^data:image/(.*?);base64,(.*)", src)
            if match:
                _, data = match.groups()
                img_upload.append((io.BytesIO(base64.b64decode(data)), img))
            continue
        if src.startswith("file://"):
            warnings.append("HTML contains reference to local file")
            continue
        psrc = urlparse(src)
        if src.startswith("/") or psrc.netloc == req.get_host():  # local url
            rslr = resolve(psrc.path)

            # already uploaded image or thumbnail, let it be
            if rslr.view_name in {"notebook:get-thumbnail", "notebook:get-file"}:
                continue
        else:  # href: download
            try:
                d_img = None
                if upload_images:
                    d_img = io.BytesIO(protected_http_client.get(src))
                img_upload.append((d_img, img))
            except Exception as e:
                logger.warning("Error opening URL from sanitized HTML: '%s'", src, exc_info=True)
                message = f"Error opening URL: {src} ({e})"
                warnings.append(message)
                img.attrs["src"] = ""
                img.attrs["alt"] = message
        # print(img)

    if upload_images:
        res_files = []
        for idx, (iu, img) in enumerate(img_upload, 1):
            assert iu is not None
            ct = magic.from_buffer(iu.read(), mime=True)
            iu.content_type = ct
            name = f"image_{idx}.{ct.split('/')[1]}"
            iu.seek(0)
            sf = save_file(iu, name)
            img.attrs["src"] = reverse("notebook:get-file", args=[sf.pk])
            res_files.append(sf)

    # print(soup)
    return {
        # "html": "<p>Hello world</p>",
        "html": html_sanitization.SANITIZER.clean(str(soup)),
        "files": res_files if upload_images else img_upload,
        "warnings": warnings,
    }


def record_tag_filter(project: Project | None, data, deleted=False) -> set[int] | None:
    tags = data.get("tags")
    if tags:
        try:
            tags = json.loads(tags)
            assert isinstance(tags, list) and all(isinstance(tag, str) for tag in tags)
            q = models.RecordVersion.objects.filter(record__project=project, latest=True)
            if not deleted:
                q = q.filter(record__deleted__isnull=True)
            for tag in tags:
                q = q.filter(tags__name=tag)
            return set(q.values_list("record_id", flat=True))
        except Exception as e:
            logger.warning("record_tag_filter failed: %s", e, exc_info=True)
    return None


def record_person_filter(project: Project | None, data, deleted=False) -> set[int] | None:
    person = data.get("person")
    if person:
        try:
            person = json.loads(person)
            assert isinstance(person, int)
            q = models.RecordVersion.objects.filter(record__project=project, latest=True)
            if not deleted:
                q = q.filter(record__deleted__isnull=True)
            q = q.filter(user__pk=person)
            return set(q.values_list("record_id", flat=True))
        except Exception as e:
            logger.warning("record_person_filter failed: %s", e, exc_info=True)
    return None


# def file_access_check(proj, rec, fid):
#     query_to_dicts(
#         """SELECT * FROM sxnotebook_record AS rec
#             LEFT JOIN sxnotebook_recordversion AS rv ON rv.record_id  = rec.id
#             LEFT JOIN sxnotebook_recordversion_files AS rvf ON rvf.recordversion_id = rv.id
#             WHERE rec.project_id = %d AND rec.id = %d AND rvf.recordfile_id = %s
#         """.format(
#             models.Record._meta.db_table,
#             models.RecordVersion._meta.db_table,
#             models.RecordVersion.files.through._meta.db_table,
#         ),
#         proj, rec, fid
#     )


def file_access_check(fid: int) -> bool:
    qd = query_to_dicts(
        """SELECT rec.project_id as project_id FROM {} AS rec
            LEFT JOIN {} AS rv ON rv.record_id  = rec.id
            LEFT JOIN {} AS rvf ON rvf.recordversion_id = rv.id
            WHERE rvf.recordfile_id = %s
        """.format(
            models.Record._meta.db_table,
            models.RecordVersion._meta.db_table,
            models.RecordVersion.files.through._meta.db_table,
        ), str(fid)
    )
    pids = {q["project_id"] for q in qd}
    return not pids or Project.objects.filter(pk__in=pids).count() > 0

# def importMHTML(of):
#     parser = MHTMLParser(of)
#     html = parser.parts[0]["body"].decode('utf-8')
#     soup = bs4.BeautifulSoup(html, features="lxml")
#     body = soup.find("body")
#     srcs = set()
#     for img in body.find_all("img"):
#         src = img.get("src")
#         if src:
#             srcs.add(src)

#     src2file = {}
#     path2file = {}
#     files_list = {}  # 'ordered set'

#     # print(srcs, list(files.keys()))
#     for src in srcs:
#         fname = os.path.split(src)[1]
#         if fname in files:
#             fls = files[fname]
#             if len(fls) == 1:
#                 f = fls[0]
#             else:
#                 raise Exception("oh")
#             loc = f["headers"][b"Content-Location"]
#             rf = path2file.get(loc)
#             if rf is None:
#                 fio = io.BytesIO(f["body"])
#                 fio.name = loc.decode("utf-8")
#                 fio.content_type = f["headers"][b"Content-Type"].decode("utf-8")
#                 rf = save_file(fio)
#                 path2file[loc] = rf

#             src2file[src] = rf
#             if rf.pk not in files_list:
#                 files_list[rf.pk] = rf

#     for img in body.find_all("img"):
#         src = img.get("src")
#         if src in src2file:
#             rf = src2file[src]
#             img.attrs["src"] = reverse("notebook:get-file", args=[rf.pk])
#             img.attrs["loading"] = "lazy"
#             # srcs.add(src)
#     return "".join(str(t) for t in soup.find("body").contents), list(files_list.values())
