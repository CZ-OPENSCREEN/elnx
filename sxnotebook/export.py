import json
import os
import re
import io
import zipfile
from collections import defaultdict

from django.utils.text import slugify

from screenx.api import serializers as s_serializers
from screenx.models import Project
# from screenx import export
from .api import serializers as n_serializers
from types import MappingProxyType

INDENT = 2


def isdir(z, name):
    return any(x.startswith("%s/" % name.rstrip("/")) for x in z.namelist())


def checkdir(z, path):
    if isdir(z, path):
        m = re.match(r'(.*)(\d+)$', path)
        if m:
            n = int(m.group(2)) + 1
            return checkdir(z, f"{m.group(1)}{n}")
        else:
            return checkdir(z, f"{path}1")
    else:
        return path


def isfile(z, path):
    return path in z.namelist()


def checkpath(z, path):
    if isfile(z, path):
        m = re.match(r'(.*)(\d+)(\.[A-z0-9]{1-4})?$', path)
        if m:
            n = int(m.group(2)) + 1
            return checkpath(z, f"{m.group(1)}{n}{m.group(3)}")
        else:
            return checkpath(z, f"{path}1{m.group(3)}")
    elif isdir(z, path):
        m = re.match(r'(.*)(\d+)$', path)
        if m:
            n = int(m.group(2)) + 1
            return checkpath(z, f"{m.group(1)}{n}")
        else:
            return checkpath(z, f"{path}1")
    else:
        return path


def get_dict_name(d, k):
    if d.get(k):
        return {"name": d.get(k)["name"]}
    else:
        return {"name": None}


class NotebookExport(object):

    def __init__(self, ids, project_url):
        self.ids = ids
        self.project_url = project_url
        self.current_project = None

    async_export = True

    def run(self):
        zip_io = io.BytesIO()
        with zipfile.ZipFile(zip_io, mode='w', compression=zipfile.ZIP_DEFLATED) as backup_zip:
            for project in Project.objects_all.filter(id__in=self.ids):
                self.current_project = project
                self.write2zip(backup_zip, project)
        # response = HttpResponse(zip_io.getvalue(), content_type='application/x-zip-compressed')
        # response['Content-Disposition'] = 'attachment; filename=%s' % 'notebook_export' + ".zip"
        # response['Content-Length'] = zip_io.tell()
        return zip_io

    def write_record(self, zf, record, root_path):
        latest = record.recordversion_set.get(latest=True)
        latest_dict = n_serializers.RecordVersionSerializer(
            latest,
            allowed=["label", "text", "plaintext", "created", "files", "tags", "metadata"],
        ).data

        url_base = self.project_url.replace("9999", r"(\d+)")

        patterns = {
            "collection": re.compile(
                rf"({url_base}/(\d+))"
            ),
            "record": re.compile(
                rf"({url_base}/rec-(\d+)/(?:latest|v\d+))"
            )
        }

        self_ref = defaultdict(set)
        for pn, p in patterns.items():
            for m, pid, xid in p.findall(latest.text):
                self_ref[pn].add((m, int(pid), int(xid)))

        if self_ref:
            latest_dict["self_ref"] = {k: list(v) for k, v in self_ref.items()}

        latest_dict["user"] = {"username": latest.user.username}
        latest_dict["orig_id"] = record.pk
        path = checkdir(zf, os.path.join(root_path, f"{slugify(latest_dict['label'])}"))
        filepath2path = {}
        files_list = []
        for file in latest.files.all():
            file_json = n_serializers.RecordFileSerializer(
                file, allowed=["id", "created", "name", "type", "md5hash"]
            ).data
            files_list.append(file_json)
            basefilepath = file.file.file.name
            filename_split = file.name.split(".")
            if len(filename_split) > 1:
                fnbase = '.'.join(filename_split[:-1])
                suffix = filename_split[-1]
            else:
                fnbase = filename_split[0]
                suffix = ""
            timestamp = str(int(file.created.timestamp()))
            with open(basefilepath, "rb") as f:
                zf.writestr(f"{path}/files/{fnbase}_{timestamp}.{suffix}", f.read())
            file_json["name"] = f"{fnbase}_{timestamp}.{suffix}"
            if file.type.startswith("image") or file.type.startswith("video"):
                filepath2path[file.url] = f"./files/{fnbase}_{timestamp}.{suffix}"
                if file.json_data:
                    filepath2path[file.json_data] = f"./files/{fnbase}_{timestamp}.json"
                    with open(f"{basefilepath}_json", "rb") as f:
                        zf.writestr(f"{path}/files/{fnbase}_{timestamp}.json", f.read())
                ltn = file.url_thumbnail_large
                if ltn:
                    p = f"{basefilepath}_tn_large"
                    if os.path.exists(p):
                        filepath2path[ltn] = f"./files/{fnbase}_{timestamp}_tn_large.jpg"
                        with open(f"{basefilepath}_tn_large", "rb") as f:
                            zf.writestr(
                                f"{path}/files/{fnbase}_{timestamp}_tn_large.jpg", f.read()
                            )
                    else:
                        filepath2path[ltn] = f"./files/{fnbase}_{timestamp}.{suffix}"
                stn = file.url_thumbnail_small
                if stn:
                    p = f"{basefilepath}_tn_small"
                    if os.path.exists(p):
                        filepath2path[stn] = f"./files/{fnbase}_{timestamp}_tn_small.jpg"
                        with open(f"{basefilepath}_tn_small", "rb") as f:
                            zf.writestr(
                                f"{path}/files/{fnbase}_{timestamp}_tn_small.jpg", f.read()
                            )
                    else:
                        filepath2path[stn] = f"./files/{fnbase}_{timestamp}.{suffix}"
        latest_dict["files"] = files_list
        for old, new in filepath2path.items():
            latest_dict["text"] = latest_dict["text"].replace(old, new)
        zf.writestr(f"{path}/record.json", json.dumps(latest_dict, indent=INDENT))
        zf.writestr(f"{path}/record.html", latest_dict["text"])

    def write_collection(self, zf, collection, root_path, root=False):
        c_data = n_serializers.CollectionSerializer(
            collection,
            # exclude=["id", "pk", "_label", "url", ],
            allowed=["name", "slug", "created", "custom_sort", "tags"]
        ).data
        if root:
            path = root_path
        else:
            path = checkdir(zf, os.path.join(root_path, f"{slugify(collection.name)}"))
        c_data["orig_id"] = collection.pk

        zf.writestr(f"{path}/collection.json", json.dumps(c_data, indent=INDENT))
        for record in collection.record_set.filter(concept=False, deleted__isnull=True):
            self.write_record(zf, record, path)
        for col in collection.children.all():
            self.write_collection(zf, col, path)

    def write2zip(self, zf, project):
        s = s_serializers.ProjectSerializer(
            project,
            exclude=[
                "id", "pk", "_label", "api_url", "project_parent_id",
                "funding", "financing", "public"
            ],
            include=["access", "type", "status", "created_by", "financing_model", "roles", "tags"]
        )
        p_data = s.data
        p_data["orig_id"] = project.pk
        p_data["type"] = get_dict_name(p_data, "type")
        p_data["status"] = get_dict_name(p_data, "status")
        # p_data["access"] = get_dict_name(p_data, "access")
        p_data["financing_model"] = get_dict_name(p_data, "financing_model")
        p_data["created_by"] = {
            key: value for key, value
            in p_data["created_by"].items()
            if key in ("username",)
        } if p_data["created_by"] else {"username": None}
        p_data["roles"] = [
            {"role": role["role"], "user": {"username": role["user"]["username"]}}
            for role in p_data["roles"]
        ]
        p_data["parameters"] = [
            {"label": p.label, "ontology": p.ontology, "parameter_name": p.name, "iri": p.iri}
            for p in project.parameters.all()
        ]
        s_modified = project.modified.strftime("%Y-%m-%d_%H-%M-%S")
        root_path = f"{slugify(s_modified)}_{slugify(project.name)}"
        # zf.mkdir(root_path) for Python 3.11
        zf.writestr(f"{root_path}/project.json", json.dumps(p_data, indent=INDENT))
        root_collection = project.collection_set.filter(parent__isnull=True)
        if root_collection:
            self.write_collection(zf, root_collection.first(), root_path, root=True)


class ELNFormatExport(NotebookExport):

    RO_CRATE_NODE = MappingProxyType({
        "@id": "ro-crate-metadata.json",
        "@type": "CreativeWork",
        # define the RO-Crate specification being used
        "conformsTo": {"@id": "https://w3id.org/ro/crate/1.1"
        },
        "about": {"@id": "./"}
    })

    ROOT_NODE = {
        "@id": "./",
        "@type": "Dataset",
        "schema:name": None,
        "schema:hasPart": []
    }

    RO_CRATE_METADATA = {
        # defines JSON-LD context to interpret JSON keys
        "@context": {
            "schema": "http://schema.org/"
        },
        "@graph": None
    }

    def __init__(self, ids, project_url):
        super().__init__(ids, project_url)
        # To archive the structure of the notebook for RO-Crate metadata file
        self.archive_structure = {}
        self.current_project_structure = None

    def run(self):
        zip_io = io.BytesIO()
        self.archive_structure = {}
        with zipfile.ZipFile(zip_io, mode='w', compression=zipfile.ZIP_DEFLATED) as backup_zip:
            for project in Project.objects_all.filter(id__in=self.ids):
                self.current_project = project

                # Add the initial part of RO-crate metadata
                # self.arcive_structure = 
                # self.current_project_structure = 
                self.current_project_structure = {slugify(project.name)}

                # I need to track how the structure is created when making the zip
                self.write2zip(backup_zip, project)
            self.add_ro_crate_metadata(backup_zip)
        return zip_io
    
    def add_ro_crate_metadata(self, backup_zip):
        graph = []

        graph.append(self.RO_CRATE_NODE)

        root_node = self.ROOT_NODE.copy()
        root_node["schema:name"] = self.current_project.name
        # but still need to add hasParts
        graph.append(self.ROOT_NODE)

        ro_crate_metadata = self.RO_CRATE_METADATA.copy()
        ro_crate_metadata["@graph"] = graph
        backup_zip.writestr("ro-crate-metadata.json", json.dumps(ro_crate_metadata, indent=2))