import json
import os
import uuid
import hashlib

from screenx.imports import ScreenxImport
from screenx.models import (
    Project, ProjectRole, ProjectType, ProjectStatus, ProjectParameter, FinancingModel, User
)
from .models import Collection, Record, RecordFile, RecordVersion
from django.utils.dateparse import parse_datetime
from django.conf import settings
from django.utils.timezone import now


def assure_in_hierarchy(hierarchy, h):
    if h not in hierarchy:
        hierarchy[h] = {}
    return hierarchy[h]


def content_file_path(date):
    return os.path.join(
        'notebook', date.strftime("%Y"), date.strftime("%m"), date.strftime("%d")
    )


def _get_users(path):
    d = set(os.listdir(path))
    res = set()
    if "project.json" in d:
        with open(os.path.join(path, "project.json")) as j:
            data = json.load(j)
            for role in data.get("roles") or []:
                username = (role.get("user") or {}).get("username")
                if username:
                    res.add(username)
            cb = (data.get("created_by") or {}).get("username")
            if cb:
                res.add(cb)
    elif "record.json" in res:
        with open(os.path.join(path, "record.json")) as j:
            data = json.load(j)
            username = (data.get("user") or {}).get("username")
            if username:
                res.add(username)

    for item in d:
        pth = os.path.join(path, item)
        if os.path.isdir(pth):
            res.update(_get_users(pth))
    return res


def check_users(path):
    users = _get_users(path)
    cusers = set(User.objects.filters(username__in=users).values_list("usernae", flat=True))
    return users - cusers


def create_record(record_data, project, collection, path):
    filemoves = []
    record_json = record_data["record.json"]
    user = User.objects.get(username=record_json["user"]["username"])
    record = Record(
        project=project, collection=collection,
        created=record_json["created"], user=user,
        imported=now()
    )
    record.save()
    version = RecordVersion(
        record=record, label=record_json["label"], text=record_json["text"],
        plaintext=record_json["plaintext"], created=record_json["created"],
        modified=record_json["created"], user=user
    )
    version.save()
    image_urls = {}
    for file in record_json["files"]:
        original_filename = file["name"]
        original_file_directory = os.path.join(path, "files")
        original_file_path = os.path.join(original_file_directory, original_filename)
        assert os.path.exists(original_file_path)
        fid = str(uuid.uuid4())
        while RecordFile.objects.filter(id=fid).count() > 0:
            fid = str(uuid.uuid4())

        ct = file["type"]
        # md5 = file["md5hash"]
        rf_created = False
        with open(original_file_path, "rb") as f:
            md5 = hashlib.md5(f.read()).hexdigest()
        try:
            rf = RecordFile.objects.get(md5hash=md5, type=ct)
            new_file_path = rf.file.path
        except RecordFile.DoesNotExist:
            rf = RecordFile(
                id=fid,
                type=ct,
                name=os.path.basename(file["name"]),
                created=file["created"],
                md5hash=md5
            )
            created = parse_datetime(file["created"])
            file_directory = content_file_path(created)
            filename = str(rf.id)
            new_file_path = os.path.join(file_directory, filename)
            os.makedirs(os.path.join(settings.MEDIA_ROOT, file_directory), exist_ok=True)
            # os.replace(original_file_path, os.path.join(settings.MEDIA_ROOT, new_file_path))
            filemoves.append((
                original_file_path,
                os.path.join(settings.MEDIA_ROOT, new_file_path)
            ))
            rf.file = new_file_path
            rf.save()
            rf_created = True

        file_name, file_ext = os.path.splitext(file["name"])
        filename = str(rf.id)
        if file['type'].startswith("image"):
            image_urls[f"./files/{original_filename}"] = rf.url
            for tn, url in (
                    ("_tn_large", "url_thumbnail_large"),
                    ("_tn_small", "url_thumbnail_small"),
                    ("_tn_full", "url_thumbnail_full")
            ):
                tn_file_name = f"{file_name}{tn}.jpg"
                if os.path.exists(os.path.join(original_file_directory, tn_file_name)):
                    image_urls[os.path.join(".", "files", tn_file_name)] = getattr(rf, url)
                    if rf_created:

                        filemoves.append((
                            os.path.join(original_file_directory, tn_file_name),
                            os.path.join(settings.MEDIA_ROOT, f"{new_file_path}{tn}")
                        ))
            for suffix in ("json",):
                orig_file_path, orig_ext = os.path.splitext(original_file_path)
                pth = f"{orig_file_path}.{suffix}"
                if os.path.exists(pth):
                    filemoves.append((
                        f"{pth}",
                        os.path.join(settings.MEDIA_ROOT, f"{new_file_path}_{suffix}")
                    ))
        version.files.add(rf)

    for old_url, new_url in image_urls.items():
        version.text = version.text.replace(old_url, new_url)
    version.save()

    for tag in record_json["tags"]:
        version.tags.add(tag)

    return filemoves


def create_collection(collection_data, project, parent, path):
    filemoves = []
    collection_json = collection_data["collection.json"]
    collection = Collection(
        name=collection_json["name"], slug=collection_json["slug"], project=project,
        parent=parent, created=collection_json["created"]
    )
    collection.save()
    for tag in collection_json["tags"]:
        collection.tags.add(tag)
    for k, c in collection_data.items():
        if k not in ("project.json", "collection.json", "record.json"):
            if "collection.json" in c:
                filemoves.extend(create_collection(c, project, collection, f"{path}/{k}"))
            if "record.json" in c:
                filemoves.extend(create_record(c, project, collection, f"{path}/{k}"))
        elif k == "record.json":
            filemoves.extend(create_record(c, project, collection, f"{path}/{k}"))
    return filemoves


class NotebookImport(ScreenxImport):

    name = "notebooks"
    label = "Notebooks"
    component = "Notebooks"
    permissions = ('sxnotebook.import_notebook', )
    extract_archive = True
    import_from_fileimport = True

    def file_check(self, ofs, importfiles, *args):
        hierarchy = {}

        for f, i in ofs:
            if f.lower() in ("project.json", "collection.json", "record.json"):
                data = json.load(i)
                hs = i.name.split("/")
                hier = hierarchy
                for h in hs[3:-1]:
                    hier = assure_in_hierarchy(hier, h)
                hier[hs[-1]] = data
            else:
                hs = i.name.split("/")
                hier = hierarchy
                for h in hs[3:-1]:
                    hier = assure_in_hierarchy(hier, h)
                hier[hs[-1]] = f

        # missing_users = check_users(ofs)
        # if missing_users:
        #     return False, [f"Missing user(s): {', '.join(missing_users)}"]

        ds = {
            "messages": [f"Found {len(hierarchy)} projects/notebooks."],
            "warnings": [],
            "projects": hierarchy
        }

        return True, ds

    def run_with_fileimport(self, fileimport, **params):
        filemoves = []
        for filename, project_path in fileimport.get_files(self.name):
            data = fileimport.get_meta(self.name, filename)
            projects = data["check"]["projects"]
            for path, project_structure in projects.items():
                project_json = project_structure["project.json"]
                m_project = Project(**{
                    k: v for k, v in project_json.items()
                    if k not in {
                        "status", "type", "financing_model",
                        "created_by", "roles", "tags", "parameters"
                    }
                })
                m_project.status = ProjectStatus.objects.get(name=project_json["status"]["name"])
                m_project.type = ProjectType.objects.get(name=project_json["type"]["name"])
                m_project.financing_model = FinancingModel.objects.get(
                    name=project_json["financing_model"]["name"]
                )
                m_project.created_by = User.objects.get(
                    username=project_json["created_by"]["username"]
                )
                m_project.save()
                for tag in project_json["tags"]:
                    m_project.tags.add(tag)
                prs = []
                for role in project_json["roles"]:
                    user = User.objects.get(username=role["user"]["username"])
                    prs.append(ProjectRole(role=role["role"], user=user, project=m_project))
                ProjectRole.objects.bulk_create(prs)
                pars = []
                for parameter in project_json["parameters"]:
                    pars.append(ProjectParameter(
                        project=m_project,
                        name=parameter["parameter_name"],
                        ontology=parameter["ontology"],
                        iri=parameter["iri"],
                        label=parameter["label"]
                    ))
                ProjectParameter.objects.bulk_create(pars)
                filemoves.extend(
                    create_collection(
                        {k: v for k, v in project_structure.items() if k != "project.json"},
                        m_project, None, f"{project_path}/{path}"
                    )
                )

        for old, new in filemoves:
            os.replace(old, new)

        ds = {
            "messages": ["ALL GOOD"],
            "warnings": [],
            "files": [*fileimport.get_files(self.name)]
        }

        return True, ds
