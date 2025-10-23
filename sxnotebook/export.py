import copy
import json
import os
import re
import io
import zipfile
import datetime
import hashlib
import tempfile
import subprocess
from pathlib import Path
from collections import defaultdict

from django.utils.text import slugify

from screenx.api import serializers as s_serializers
from screenx.models import Project
from screenx.file_utils import join_path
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
        self.root_path = None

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
        path = checkdir(zf, join_path(root_path, f"{slugify(latest_dict['label'])}"))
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
            path = checkdir(zf, join_path(root_path, f"{slugify(collection.name)}"))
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
        self.root_path = root_path
        # zf.mkdir(root_path) for Python 3.11
        zf.writestr(f"{root_path}/project.json", json.dumps(p_data, indent=INDENT))
        root_collection = project.collection_set.filter(parent__isnull=True)
        if root_collection:
            self.write_collection(zf, root_collection.first(), root_path, root=True)

# Exporter to ELN archive, here is ELN format specification: https://github.com/TheELNConsortium/TheELNFileFormat/blob/master/SPECIFICATION.md
# It is elabFTW style ELN exporter - it creates a zip folder with at most 1 level of hierarchy + most of the metadata is in ro-crate-metadata file itself as opposed to in inidividual record files
# To represent collections the class uses keywords
class ELNFormatExport(NotebookExport):
    PERSON_PREFIX = "#person-"
    COLLECTION_PREFIX    = "#collection-"
    ROLE_PREFIX = "#role-"

    RO_CRATE_METADATA = {
        "@context": "https://w3id.org/ro/crate/1.2/context",
        "@graph": [
            {
                "@id": "ro-crate-metadata.json",
                "@type": "CreativeWork",
                "conformsTo": {"@id": "https://w3id.org/ro/crate/1.2"
                },
                "about": {"@id": "./"},
                "sdPublisher": {
                    "@id": "https://www.openscreen.cz/"
                },
                "instrument": {
                    "@id": "https://elnx.org/"
                },
                "dateCreated": datetime.datetime.now().isoformat()
            },
            {
                "@id": "https://www.openscreen.cz/",
                "@type": "Organization",
                "name": "CZ-OPENSCREEN",   
                "description": "CZ-OPENSCREEN is a state-of-the-art infrastructure for chemical biology and genetics offering open access to potential users. Our mission is to identify new molecular probes and to develop new tools for the research of chemical compounds – candidates for the development of new potential therapeutics.", 
                "url": "https://www.openscreen.cz/"            
            },
            {
                "@id": "https://elnx.org/",
                "@type": "SoftwareApplication",
                "name": "ELNX",
                "description": "ELNX is a universal electronic laboratory notebook (ELN) designed for seamless integration into your everyday work routine with user-friendliness in mind.",
                "url": "https://elnx.org/"
            }
        ]
    }
    
    # def process_roles(self, )
    
    def process_and_write_files(self, zf, record, record_path, file_entries):
        has_parts = []
        for file in record.files.all():
            basefilepath = file.file.file.name
            file_path = os.path.join(record_path, file.name)

            with open(basefilepath, "rb") as f:
                file_bytes = f.read()
                # elab uses sha256, but we use md5
                sha256_hash = hashlib.sha256(file_bytes).hexdigest()
                zf.writestr(os.path.join(self.root_path, file_path[2:]), file_bytes)

            file_entries.append(self.build_file_node(file_path, sha256_hash))
            has_parts.append({"@id": file_path})
        return has_parts

    def process_record(self, zf, record, dataset_entries, file_entries, person_entries, collection_entries):
        record = record.recordversion_set.get(latest=True)
        record_path = os.path.join(".", record.label) + "/"
        has_parts = self.process_and_write_files(zf, record, record_path, file_entries)

        record_node = self.build_dataset_node(record, record_path, has_parts, collection_entries)
        self.add_unique(record_node, dataset_entries)

        person_node = self.build_person_node(record.user)
        self.add_unique(person_node, person_entries)

    def process_collection(self, zf, collection, dataset_entries, file_entries, person_entries, collection_entries, root=False):     
        if not root:
            collection_node = self.build_collection_node(collection)
            self.add_unique(collection_node, collection_entries)

        for record in collection.record_set.filter(concept=False, deleted__isnull=True):
            self.process_record(zf, record, dataset_entries, file_entries, person_entries, collection_entries)
        for col in collection.children.all():
            self.process_collection(zf, col, dataset_entries, file_entries, person_entries, collection_entries)
        
    def write2zip(self, zf, project):
        s_modified = project.modified.strftime("%Y-%m-%d_%H-%M-%S")
        self.root_path = f"{slugify(s_modified)}_{slugify(project.name)}"

        dataset_entries = []
        file_entries = []
        person_entries = []
        role_entries = []
        collection_entries = []

        root_collection = project.collection_set.filter(parent__isnull=True)
        if root_collection:
            self.process_collection(zf, root_collection.first(), dataset_entries, file_entries, person_entries, collection_entries, root=True)

        roles = project.projectrole_set.all()

        for role in roles:
            role_node = self.build_role_node(role)
            self.add_unique(role_node, role_entries)

            person_node = self.build_person_node(role.user)
            self.add_unique(person_node, person_entries)

        root_node = self.build_root_dataset_node(project, self.get_ids(dataset_entries), self.get_ids(role_entries))

        ro_crate_metadata = self.build_ro_create_metadata(root_node, dataset_entries, file_entries, person_entries, role_entries, collection_entries)
        zf.writestr(f"{self.root_path}/ro-crate-metadata.json", json.dumps(ro_crate_metadata, indent=INDENT))

    def add_unique(self, entry, entries):
        if entry not in entries:
            entries.append(entry)

    # Collections represented as keywords and joined with already existing list
    # There were some softwares (e.g. PASTA) which dont support keywords as a list -> make it a comma-separated str
    def get_all_keywords(self, record, collection_names):
        keywords = collection_names.copy()
        keywords.extend([tag.name for tag in record.tags.all()])
        return ",".join(keywords)

    def get_ids(self, entries):
        ids = []
        for entry in entries:
            ids.append({ "@id": entry.get("@id") })
        return ids
    
    def get_encoding_format(self, file_path):
        extension = file_path.split('.')[-1].lower() if '.' in file_path else ''
        format_map = {
            'json': 'application/json',
            'html': 'text/html',
            'txt': 'text/plain',
            'png': 'image/png',
            'jpg': 'image/jpeg',
            'jpeg': 'image/jpeg',
            'pdf': 'application/pdf',
            'csv': 'text/csv',
            'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'xls': 'application/vnd.ms-excel',
        }
        return format_map.get(extension, 'text/html')
    
    def build_dataset_node(self, record, path, has_parts, collection_entries):
        node = {
            "@id": path,
            "@type": "Dataset",
            "name": path.strip('/').split('/')[-1],
            "hasPart": has_parts, 
            "author": {"@id": self.get_custom_id(self.PERSON_PREFIX, record.user.pk)},
            "encodingFormat": "text/html",
            "text": record.text,
            "description": "Description: " + record.plaintext,
            "dateCreated": record.created.isoformat(),
            # to avoid creating custom properties, I wrap the custom fields with an official property
            "additionalProperty": [
                self.build_property_node("plaintext", record.plaintext),
                self.build_property_node("orig_id", record.pk)
            ]
        }
        about = []
        collection_names = []
        for collection_entry in collection_entries:
            about.append({"@id": collection_entry.get("@id")})
            collection_names.append(collection_entry.get("name"))
        if about:
            node["about"] = about
        
        keywords = self.get_all_keywords(record, collection_names)
        if keywords:
            node["keywords"] = keywords

        if record.metadata:
            node["additionalProperty"].append(self.build_property_node("metadata", record.metadata))
        
        return node
    
    def build_property_node(self, name, value):
        return {
            "@type": "PropertyValue",
            "name": name,
            "value": value,
        }
    
    def build_file_node(self, path, sha256_hash):
        return {
            "@id": path,
            "@type": "File",
            "name": path.strip('/').split('/')[-1],
            "encodingFormat": self.get_encoding_format(path),
            "sha256": sha256_hash,
        }
    
    def build_collection_node(self, collection):
        return {
            "@id": self.get_custom_id(self.COLLECTION_PREFIX, collection.pk),
            "@type": "Collection",
            "name": collection.name
        }
    
    def build_role_node(self, role):
        return {
            "@id": self.get_custom_id(self.ROLE_PREFIX, role.pk),
            "@type": "Role",
            "roleName": role.role,
            "author": {
                # can I assume that the created name here is always the same?
                # TODO: not good that I am making it multiple times
                "@id": self.get_custom_id(self.PERSON_PREFIX, role.user.pk)
            }
        }

    def build_person_node(self, user):
        node = {
            "@id": self.get_custom_id(self.PERSON_PREFIX, user.pk),
            "@type": "Person"
        }
        if user.first_name and user.last_name:
            node["givenName"] = user.first_name
            node["familyName"] = user.last_name
        else:
            node["userName"] = user.username
        
        return node
    
    def get_custom_id(self, prefix, pk):
        return prefix + str(pk)
      
    def build_root_dataset_node(self, project, has_parts, contributors):
        node = {
            "@id": "./",
            "@type": "Dataset",
            "name": project.name,
            "hasPart": has_parts,
            "description": "This is a .eln export from ELNX",
            "license": { "@id": "https://creativecommons.org/licenses/by-nc-sa/4.0/" },
            "datePublished": datetime.datetime.now().isoformat(),
            # to avoid creating custom properties, I wrap the custom fields with an official property
            "additionalProperty": [
                self.build_property_node("short_name", project.short_name),
                self.build_property_node("description", project.description),
                self.build_property_node("access", project.access),
                self.build_property_node("orig_id", project.pk),
                #self.build_property_node("parameters", project.parameters),
                self.build_property_node("type", str(project.type)),
                self.build_property_node("status", str(project.status)),
                self.build_property_node("financing_model", str(project.financing_model)),
            ]
        }
        if contributors:
            node["contributors"] = contributors    
        return node
    
    def build_ro_create_metadata(self, root_node, *entry_lists):
        metadata = copy.deepcopy(self.RO_CRATE_METADATA)
        graph = metadata.setdefault("@graph", [])
        graph.append(root_node)
        for entries in entry_lists:
            if entries:
                graph.extend(entries)
        return metadata
