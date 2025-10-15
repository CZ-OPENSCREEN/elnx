import copy
import json
import os
import re
import io
import zipfile
import datetime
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
            self.post_process_zip(backup_zip)
        # response = HttpResponse(zip_io.getvalue(), content_type='application/x-zip-compressed')
        # response['Content-Disposition'] = 'attachment; filename=%s' % 'notebook_export' + ".zip"
        # response['Content-Length'] = zip_io.tell()
        return zip_io
    
    def post_process_zip(self, backup_zip):
        pass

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

# ELNFormat specification: https://github.com/TheELNConsortium/TheELNFileFormat/blob/master/SPECIFICATION.md
class ELNFormatExport(NotebookExport):

    RO_CRATE_METADATA = {
        "@context": "https://w3id.org/ro/crate/1.1/context",
        "@graph": [
            {
                "@id": "ro-crate-metadata.json",
                "@type": "CreativeWork",
                "conformsTo": {"@id": "https://w3id.org/ro/crate/1.1"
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

    def __init__(self, ids, project_url):
        super().__init__(ids, project_url)
        self.archive_structure = {}
        self.current_project_structure = None
    
    def post_process_zip(self, backup_zip):
        self.add_ro_crate_metadata(backup_zip)
    
    def add_ro_crate_metadata(self, backup_zip):
        processed_zip_files = self.extract_file_paths(backup_zip)

        file_entries = []
        directory_structure = {}
        root_has_parts = []

        for file_path in processed_zip_files:
            # create File entries
            if not file_path.endswith('/'):
                file_entries.append(self.build_file_node(file_path))

            # build the dir structure
            self.build_directory_structure(directory_structure, file_path)

            # get root hasParts
            if '/' not in file_path or (file_path.count('/') == 1 and file_path.endswith('/')):
                root_has_parts.append({"@id": file_path})
        
        # convert the structure to Dataset entries
        dataset_entries = self.convert_directory_structure(directory_structure)
        
        root_node = self.build_root_dataset_node(self.current_project.name, "./", root_has_parts)
        ro_crate_metadata = self.build_ro_create_metadata(root_node, dataset_entries, file_entries)
        
        backup_zip.writestr(f"{self.root_path}/ro-crate-metadata.json", json.dumps(ro_crate_metadata, indent=INDENT))

    # for some reason simple zip.namelist() wouldn't print folder names in this case, so this method takes over
    def extract_file_paths(self, backup_zip):
        stripped_zip_files = self.strip_root_folder(backup_zip.namelist()) 
        all_paths = set(stripped_zip_files)

        for file_path in stripped_zip_files:
            parts = file_path.split('/')
            for i in range(1, len(parts)):
                dir_path = '/'.join(parts[:i]) + '/'
                all_paths.add(dir_path)
        return all_paths
    
    def strip_root_folder(self, paths):
        prefix = f"{self.root_path}/"
        return [
            path[len(prefix):] if path.startswith(prefix) else path
            for path in paths
        ]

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

    def build_directory_structure(self, directory_structure, file_path):
        parts = file_path.strip('/').split('/')
        current = directory_structure

        for i, part in enumerate(parts):
            if not part: 
                continue
            
            if i == len(parts) - 1 and not file_path.endswith('/'):
                current[part] = {}
            else:
                if part not in current:
                    current[part] = {}
                current = current[part]                       

    def convert_directory_structure(self, directory_structure, current_path=""):
        entries = []
        seen_ids = set()
        
        for name, contents in directory_structure.items():
            dir_path = f"{current_path}{name}/" if current_path else f"{name}/"            
            has_parts = []            
            items_to_process = self.get_items_to_process(contents)

            subdirs = {k: v for k, v in items_to_process if isinstance(v, dict) or (v is None and isinstance(k, str))}
            for subdir_name in subdirs:
                file_path = dir_path + subdir_name
                has_parts.append({"@id": file_path})

                self.add_unique_entry(entries, seen_ids,
                    self.build_dataset_node(dir_path, has_parts)
                )

                nodes = self.convert_directory_structure(subdirs, dir_path)
                self.add_unique_entry(entries, seen_ids, nodes)
        
        return entries

    def get_items_to_process(self, contents):
        if isinstance(contents, dict):
            return contents.items()
        elif isinstance(contents, list):
            return [(item, None) for item in contents]
        else:
            return []

    def add_unique_entry(self,entries, seen_ids, node_or_nodes):    
        if isinstance(node_or_nodes, dict):
            nodes = [node_or_nodes]
        elif isinstance(node_or_nodes, list):
            nodes = node_or_nodes
        else:
            raise TypeError("node_or_nodes must be a dict or list of dicts")

        for node in nodes:
            node_id = node.get("@id")
            if node_id and node_id not in seen_ids:
                entries.append(node)
                seen_ids.add(node_id)
    
    def build_dataset_node(self, path, has_parts, text = None, created = None, about = None):
        node = {
            "@id": path,
            "@type": "Dataset",
            "name": path.strip('/').split('/')[-1],
            "has_parts": has_parts,         
        }
        if text:
            node["text"] = text
        if created:
            node["dateCreated"] = created.isoformat()
        if about:
            node["about"] = about
        
        return node
    
    def build_file_node(self, path):
        return {
            "@id": path,
            "@type": "File",
            "name": path.strip('/').split('/')[-1],
            "encodingFormat": self.get_encoding_format(path)
        }
    
    def build_root_dataset_node(self, name, path, has_parts):
        node = self.build_dataset_node(path, has_parts)
        node["name"] = name
        node["description"] = "This is a .eln export from ELNX"
        node["license"] = { "@id": "https://creativecommons.org/licenses/by-nc-sa/4.0/" }
        node["datePublished"] = datetime.datetime.now().isoformat()
        return node
    
    def build_ro_create_metadata(self, root_node, dataset_entries, file_entries, thing_entries = []):
        metadata = copy.deepcopy(self.RO_CRATE_METADATA)
        metadata["@graph"].append(root_node)
        metadata["@graph"].extend(dataset_entries)
        metadata["@graph"].extend(file_entries)
        if thing_entries:
            metadata["@graph"].extend(thing_entries)
        return metadata

# elabFTW style ELN format
# elabFTW does not support collection hierarchy, the ELN archive has ro-crate-metadata json and html, if a record contains any attachment, then there is a folder with the record name and the attachments inside of it
# collections will be recorded as keywords (unfor there are no tags allowed)
class ElabELNFormatExport(ELNFormatExport):
    COLLECTION_PREFIX = "#collection-"

    def post_process_zip(self, backup_zip):
        pass

    def process_record_collections(self, thing_entries, collection_names):
        about = []
        if collection_names:
            for collection_name in collection_names:
                id = self.COLLECTION_PREFIX + collection_name
                if not any(te.get("@id") == id for te in thing_entries):
                    thing_entry = self.build_thing_node(id)
                    thing_entries.append(thing_entry)
                about.append({"@id": id})
        return about
    
    def process_and_write_files(self, zf, record, record_path, file_entries):
        has_parts = []
        for file in record.files.all():
            basefilepath = file.file.file.name
            file_path = os.path.join(record_path, file.name)

            file_entries.append(self.build_file_node(file_path))
            has_parts.append({"@id": file_path})

            with open(basefilepath, "rb") as f:
                zf.writestr(os.path.join(self.root_path, file_path[2:]), f.read())
        return has_parts

    def process_record(self, zf, record, dataset_entries, file_entries, thing_entries, collection_names):
        record = record.recordversion_set.get(latest=True)
        record_path = os.path.join(".", record.label)
        has_parts = self.process_and_write_files(zf, record, record_path, file_entries)
        about = self.process_record_collections(thing_entries, collection_names)        

        record_node = self.build_dataset_node(record_path, has_parts, text=record.text, created=record.created, about=about)
        dataset_entries.append(record_node)

    def process_collection(self, zf, collection, dataset_entries, file_entries, thing_entries, collection_names, root=False):     
        if not root:
            collection_names.append(collection.name)

        for record in collection.record_set.filter(concept=False, deleted__isnull=True):
            self.process_record(zf, record, dataset_entries, file_entries, thing_entries, collection_names.copy())
        for col in collection.children.all():
            self.process_collection(zf, col, dataset_entries, file_entries, thing_entries, collection_names.copy())
        
    def write2zip(self, zf, project):
        s_modified = project.modified.strftime("%Y-%m-%d_%H-%M-%S")
        self.root_path = f"{slugify(s_modified)}_{slugify(project.name)}"

        dataset_entries = []
        file_entries = []
        thing_entries = []

        root_collection = project.collection_set.filter(parent__isnull=True)
        if root_collection:
            self.process_collection(zf, root_collection.first(), dataset_entries, file_entries, thing_entries, [], root=True)

        root_node = self.build_root_dataset_node(project.name, "./", self._get_root_has_parts(dataset_entries))

        ro_crate_metadata = self.build_ro_create_metadata(root_node, dataset_entries, file_entries, thing_entries)
        zf.writestr(f"{self.root_path}/ro-crate-metadata.json", json.dumps(ro_crate_metadata, indent=INDENT))
    
    def _get_root_has_parts(self, dataset_entries):
        has_parts = []
        for directory_entry in dataset_entries:
            has_parts.append({ "@id": directory_entry.get("@id") })
        return has_parts
    
    def build_thing_node(self, id):
        return {
            "@id": id,
            "@type": "Thing",
            "name": id.replace(self.COLLECTION_PREFIX, "")
        }
