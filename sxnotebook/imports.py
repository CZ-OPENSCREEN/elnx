import json
import os
import uuid
import hashlib
import markdown

from screenx.imports import ImportBase, register_import
from screenx.models import (
    Project, ProjectRole, ProjectType, ProjectStatus, ProjectParameter, FinancingModel, User
)
# from django.utils.dateparse import parse_datetime
from django.conf import settings
from django.utils.timezone import now
from django.urls import reverse
from django.core.exceptions import PermissionDenied

from screenx.file_utils import join_path

from .models import Collection, Record, RecordFile, RecordVersion
from .utils import html_text
from .utils_db import project_permissions, get_root_collection_name
from .constants import ROCRATE as RC
from .constants import ROCRATE_METADATA


def content_file_path(date):
    return join_path(
        'notebook', date.strftime("%Y"), date.strftime("%m"), date.strftime("%d")
    )


def _get_users(path):
    d = set(os.listdir(path))
    res = set()
    if "project.json" in d:
        with open(join_path(path, "project.json")) as j:
            data = json.load(j)
            for role in data.get("roles") or []:
                username = (role.get("user") or {}).get("username")
                if username:
                    res.add(username)
            cb = (data.get("created_by") or {}).get("username")
            if cb:
                res.add(cb)
    elif "record.json" in res:
        with open(join_path(path, "record.json")) as j:
            data = json.load(j)
            username = (data.get("user") or {}).get("username")
            if username:
                res.add(username)

    for item in d:
        pth = join_path(path, item)
        if os.path.isdir(pth):
            res.update(_get_users(pth))
    return res


def check_users(path):
    users = _get_users(path)
    cusers = set(User.objects.filter(username__in=users).values_list("username", flat=True))
    return users - cusers


@register_import
class NotebookImport(ImportBase):

    name = "notebooks"
    label = "Notebooks"
    component = "Notebooks"
    permissions = ('sxnotebook.import_notebook', )
    extract_archive = True

    def __init__(
        self, request=None, fragment=False, project=None,
        collection=None, user=None, *args, **kwargs
    ):
        super().__init__(request)
        self.collection_map = {}
        self.record_map = {}
        self.project_map = {}
        self.self_refs = []
        self.fragment = fragment
        self.project = project
        self.collection = collection
        self.now = now()
        self.user = request.user if request else user
        if project and user:
            if not project_permissions(user, project)[0]:
                raise PermissionDenied()
        else:
            if user and not self.user.has_perm("screenx.add_project"):
                raise PermissionDenied()

    def create_record(self, path, project, collection):
        filemoves = []
        with open(join_path(path, "record.json")) as o:
            record_json = json.load(o)
        if "user" in record_json:
            try:
                user = User.objects.get(username=record_json["user"]["username"])
            except User.DoesNotExist:
                raise Exception(
                    f"User '{record_json['user']['username']}: record {record_json['label']}'"
                )
        elif self.request:
            user = self.request.user
        elif self.user:
            user = self.user
        else:
            raise Exception(f"User cannot be found for record {record_json['label']}")

        record = Record(
            project=project, collection=collection,
            created=record_json["created"], user=user,
            imported=self.now
        )
        record.save()
        if "orig_id" in record_json:
            self.record_map[record_json["orig_id"]] = record.pk

        if "plaintext" in record_json:
            plaintext = record_json["plaintext"]
        else:
            plaintext = html_text(record_json["text"])
        version = RecordVersion(
            record=record, label=record_json["label"], text=record_json["text"],
            plaintext=plaintext, created=record_json["created"],
            modified=record_json["created"], user=user, metadata=record_json.get("metadata")
        )
        version.save()
        if "self_ref" in record_json:
            self.self_refs.append((version, record_json["self_ref"]))
        image_urls = {}
        for file in record_json["files"]:
            original_filename = file["name"]
            original_file_directory = join_path(path, "files")
            original_file_path = join_path(original_file_directory, original_filename)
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
                    md5hash=md5
                )
                file_directory = content_file_path(now())
                filename = str(rf.id)
                new_file_path = join_path(file_directory, filename)
                os.makedirs(join_path(settings.MEDIA_ROOT, file_directory), exist_ok=True)
                # os.replace(original_file_path, join_path(settings.MEDIA_ROOT, new_file_path))
                filemoves.append((
                    original_file_path,
                    join_path(settings.MEDIA_ROOT, new_file_path)
                ))
                rf.file = new_file_path
                rf.save()
                rf_created = True

            file_name, file_ext = os.path.splitext(file["name"])
            filename = str(rf.id)
            if file['type'].split("/")[0] in {"image", "video"}:
                image_urls[f"./files/{original_filename}"] = rf.url
                for tn, url in (
                        ("_tn_large", "url_thumbnail_large"),
                        ("_tn_small", "url_thumbnail_small"),
                        ("_tn_full", "url_thumbnail_full")
                ):
                    tn_file_name = f"{file_name}{tn}.jpg"
                    if os.path.exists(join_path(original_file_directory, tn_file_name)):
                        image_urls[join_path(".", "files", tn_file_name)] = getattr(rf, url)
                        if rf_created:

                            filemoves.append((
                                join_path(original_file_directory, tn_file_name),
                                join_path(settings.MEDIA_ROOT, f"{new_file_path}{tn}")
                            ))
                for suffix in ("json",):
                    orig_file_path, orig_ext = os.path.splitext(original_file_path)
                    pth = f"{orig_file_path}.{suffix}"
                    if os.path.exists(pth):
                        filemoves.append((
                            f"{pth}",
                            join_path(settings.MEDIA_ROOT, f"{new_file_path}_{suffix}")
                        ))
            version.files.add(rf)

        for old_url, new_url in image_urls.items():
            version.text = version.text.replace(old_url, new_url)
        version.save()
        self.recc += 1

        for tag in record_json["tags"]:
            version.tags.add(tag)

        return filemoves

    def create_recs_colls(self, path, project, collection):
        filemoves = []
        for i in os.listdir(path):
            ipath = join_path(path, i)
            if os.path.isdir(ipath):
                if os.path.exists(join_path(ipath, "collection.json")):
                    filemoves.extend(self.create_collection(ipath, project, collection))
                elif os.path.exists(join_path(ipath, "record.json")):
                    filemoves.extend(self.create_record(ipath, project, collection))
        return filemoves

    def create_collection(self, path, project, parent):
        with open(join_path(path, "collection.json")) as o:
            # collection_json = collection_data["collection.json"]
            collection_json = json.load(o)
        collection = Collection(
            name=collection_json["name"], slug=collection_json["slug"], project=project,
            parent=parent, created=collection_json["created"]
        )
        collection.save()
        self.colc += 1
        self.collection_map[collection_json["orig_id"]] = collection.pk
        for tag in collection_json["tags"]:
            collection.tags.add(tag)

        return self.create_recs_colls(path, project, collection)

    def check_hierarchy(self, directory, depth=0):
        errors = []
        pth = join_path(self.basedir, directory)
        items = os.listdir(pth)
        isrec = False
        if depth == 0:
            if not self.fragment:
                for f in ["project.json", "collection.json"]:
                    if f not in items:
                        errors.append(f"File '{f}' missing in notebook root")
        else:
            if "project.json" in items:
                errors.append(f"File 'project.json' outside root in {directory}")
            if "collection.json" in items:
                if "record.json" in items:
                    errors.append(
                        f"Directory {directory} marked both as collection and record"
                    )
            elif "record.json" in items:
                isrec = True
            else:
                errors.append(f"Unmarked directory {directory}")
        if not isrec:
            for i in items:
                ipath = join_path(pth, i)
                if os.path.isdir(ipath):
                    errors.extend(self.check_hierarchy(join_path(directory, i), depth + 1))
        return errors

    def file_check(self, directory, *args):
        if not os.path.isdir(directory):
            return False, ["Unsupported format"]

        # hierarchy = {}

        # self.herrors = []
        errors = []
        self.basedir = directory
        projects = []
        for ld in os.listdir(directory):
            if os.path.isdir(join_path(directory, ld)):
                errs = self.check_hierarchy(ld)
                if not errs:
                    projects.append(ld)
                errors.extend(errs)

        missing_users = check_users(directory)
        if missing_users:
            errors.append(f"Missing user(s): {', '.join(missing_users)}")
            # return False, [f"Missing user(s): {', '.join(missing_users)}"]
        if errors:
            return False, errors

        ds = {
            "messages": [f"Found {len(projects)} projects/notebooks."],
            "warnings": [],
            "projects": projects
        }

        return True, ds

    def extra_params(self):
        req = self.request
        assert req is not None
        return {
            "coll_url_template": req.build_absolute_uri(
                reverse("notebook:collection", args=(8888, 9999))
            ),
            "rec_url_template": req.build_absolute_uri(
                reverse("notebook:record", args=(8888, 9999, "latest"))
            ),
            "base_url": req.build_absolute_uri("/")
        }

    def remap_self_refs(self, base_url):
        for rec, maps in self.self_refs:
            t = rec.text
            if "collection" in maps:
                for url, pid, cid in maps["collection"]:
                    if pid not in self.project_map:
                        continue
                    new_path = reverse(
                        "notebook:collection",
                        args=(self.project_map[pid], self.collection_map[int(cid)])
                    )
                    new_url = f"{base_url}{new_path[1:]}"
                    t = t.replace(url, new_url)
            if "record" in maps:
                for url, pid, rid in maps["record"]:
                    if pid not in self.project_map:
                        continue
                    new_path = reverse(
                        "notebook:record",
                        args=(self.project_map[pid], self.record_map[int(rid)], "latest")
                    )
                    new_url = f"{base_url}{new_path[1:]}"
                    t = t.replace(url, new_url)
            rec.text = t
            rec.save()

    def run(self, directory, base_url, coll_url_template, rec_url_template):
        filemoves = []
        res = []
        # TODO: no tak to neeee 🤦
        Record._meta.get_field("created").auto_now_add = False
        RecordVersion._meta.get_field("created").auto_now_add = False
        for dp, dn, id_dir in self.get_files(directory):
            msgs = []
            data = self.import_files.get_meta(directory, dn)
            projects = data["check"]["projects"]
            if self.fragment and len(projects) > 1:
                return {}, (
                    False, dn, {
                        "errors": ["Cannot import more than 1 notebook inside another notebook"]
                    }
                )
            # for path, project_structure in projects.items():
            for proj in projects:
                self.recc = 0
                self.colc = 0
                proj_path = join_path(directory, dn, proj)
                pjs_path = join_path(proj_path, "project.json")
                project_json = None
                if os.path.exists(pjs_path):
                    with open(pjs_path) as o:
                        project_json = json.load(o)
                orig_id = None
                if "orig_id" in project_json:
                    orig_id = project_json.pop("orig_id")
                if not self.fragment:
                    # project_json = project_structure["project.json"]
                    m_project = Project(**{
                        k: v for k, v in project_json.items()
                        if k not in {
                            "status", "type", "financing_model",
                            "created_by", "roles", "tags", "parameters"
                        }
                    })
                    m_project.status = ProjectStatus.objects.get(
                        name=project_json["status"]["name"]
                    )
                    for model, attr in [
                        ("type", ProjectType), ("financing_model", FinancingModel)
                    ]:
                        if attr in project_json and project_json[attr]["name"]:
                            setattr(m_project, model.objects.get(name=project_json[attr]["name"]))

                    # m_project.type = ProjectType.objects.get(name=project_json["type"]["name"])
                    # m_project.financing_model = FinancingModel.objects.get(
                    #     name=project_json["financing_model"]["name"]
                    # )
                    pcb = project_json["created_by"]["username"]
                    if pcb:
                        m_project.created_by = User.objects.get(
                            username=pcb
                        )
                    m_project.save()
                    # if orig_id:
                    #     self.project_map[int(orig_id)] = m_project.pk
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
                        self.create_collection(
                            proj_path,
                            m_project, None,
                        )
                    )
                    msgs.append(
                        f"Imported project {m_project.name} with {self.colc} "
                        f"collection(s) and {self.recc} record(s)"
                    )

                else:
                    m_project = self.project
                    filemoves.extend(
                        self.create_recs_colls(
                            proj_path, m_project, self.collection or Collection.objects.get(
                                project=m_project, parent__isnull=True
                            )
                        )
                    )
                    msgs.append(
                        f"Imported {self.colc} collection(s) and {self.recc} record(s)"
                    )
                self.colc = 0
                self.recc = 0
                if orig_id:
                    self.project_map[int(orig_id)] = m_project.pk

            for old, new in filemoves:
                os.replace(old, new)

            # self.collection_map = {}
            # self.record_map = {}
            # self.self_refs = []

            ds = {
                "messages": msgs,
                "warnings": [],
                "trash": True
                # "files": [*fileimport.get_files(self.name)]
            }

            res.append((True, dn, ds))
        self.remap_self_refs(base_url)
        Record._meta.get_field("created").auto_now_add = True
        RecordVersion._meta.get_field("created").auto_now_add = True
        return {}, res

@register_import
class ELNNotebookImport(ImportBase):

    name = "eln_notebooks"
    label = "ELN Notebooks"
    component = "ElnNotebooks"
    permissions = ('sxnotebook.import_notebook',)

    def __init__(
        self, request=None, fragment=False, project=None, 
        collection=None, user=None, *args, **kwargs
    ):
        super().__init__(request)
        self.fragment = fragment
        self.project = project
        self.collection = collection
        self.now - now()
        self.user = request.user if request else user
        if project and user:
            if not project_permissions(user, project)[0]:
                raise PermissionDenied()
        else:
            if user and not self.user.has_perm("screenx.add_project"):
                raise PermissionDenied
  
    def check_eln(self, crate_path):
        errors = []

        metadata_path = os.path.join(crate_path, "ro-crate-metadata.json")
        if not os.path.exists(metadata_path):
            return ["Missing ro-crate-metadata.json (not a valid ELN crate)"]

        try:
            with open(metadata_path, "r", encoding="utf-8") as f:
                metadata = json.load(f)
        except Exception as e:
            return [f"Invalid JSON in ro-crate-metadata.json: {e}"]

        graph = metadata.get(RC["graph"])
        if not graph or not isinstance(graph, list):
            errors.append("Missing or invalid @graph in metadata")

        dataset_count = sum(1 for entry in graph if entry.get(RC["type"]) == RC["dataset"])
        if dataset_count == 0:
            errors.append("No datasets found in the ELN crate")

        structure_errors = self.check_archive_structure(crate_path)
        errors.extend(structure_errors)

        return errors

    # ELN archive structure rules:
    # - Root may contain:
    #     • ro-crate* files
    #     • Folders only
    # - Subfolders must not contain nested folders.
    @staticmethod
    def check_archive_structure(crate_path):
        errors = []
        try:
            for entry in os.listdir(crate_path):
                entry_path = os.path.join(crate_path, entry)

                if entry.startswith("ro-crate"):
                    continue

                if not os.path.isdir(entry_path):
                    errors.append(f"Invalid item at root: '{entry}' — only folders allowed.")
                    continue

                for item in os.listdir(entry_path):
                    item_path = os.path.join(entry_path, item)
                    if os.path.isdir(item_path):
                        errors.append(f"Nested folder found: '{entry}/{item}' — not allowed.")

        except Exception as e:
            errors.append(f"Error checking folder structure: {e}")
        return errors
     
    def import_eln_crate(self, crate_path):
        metadata_path = join_path(crate_path, "ro-crate-metadata.json")

        if not os.path.exists(metadata_path):
            raise Exception("Missing ro-crate-metadata.json")

        with open(metadata_path, "r", encoding="utf-8") as f:
            crate = json.load(f)

        graph = crate.get(RC["graph"], [])
        datasets = [entry for entry in graph if entry.get(RC["type"]) == RC["dataset"] and entry.get(RC["id"]) != "./"]
        root_dataset = next((entry for entry in graph if entry.get(RC["type"]) == RC["dataset"] and entry.get(RC["id"]) == "./"), None )
        files = {entry[RC["id"]]: entry for entry in graph if entry.get(RC["type"]) == RC["file"]}

        if not datasets:
            raise Exception("No datasets found in crate")
        
        if not root_dataset:
            raise Exception("Missing root dataset")

        is_elnx = self.is_elnx_export(graph)

        if not self.project:
            self.create_project(root_dataset, is_elnx)
            self.create_roles(root_dataset, graph, is_elnx)

        for dataset in datasets:
            self.create_record(graph, dataset, files, crate_path)
    
    def create_project(self, root_dataset, is_elnx):
        project_data = {
            "name": root_dataset.get(RC["name"], ""),
            "created_by": self.user
        }
        if is_elnx:
            self.get_elnx_project_data(root_dataset, project_data)

        self.project = Project.objects.create(**project_data)
        self.collection = Collection.objects.create(
            name = get_root_collection_name(self.project.pk),
            project = self.project
        )

    def create_roles(self, root_dataset, graph, is_elnx):
        # Always assign the current user as project owner
        ProjectRole.objects.create(
            role=ProjectRole.Roles.owner,
            user=self.user,
            project=self.project
        )

        if not is_elnx:
            return

        contributors = root_dataset.get(RC["contributor"])
        if not contributors:
            return

        roles_by_id = {entry[RC["id"]]: entry for entry in graph if entry.get(RC["type"]) == RC["role"]}
        persons_by_id = {entry[RC["id"]]: entry for entry in graph if entry.get(RC["type"]) == RC["person"]}

        valid_roles = dict(ProjectRole.Roles.choices)

        for contributor in contributors:
            role_data = roles_by_id.get(contributor.get(RC["id"]))
            if not role_data:
                continue

            role_name = role_data.get(RC["role_name"]) or ProjectRole.Roles.contributor

            person_ref = role_data.get(RC["author"]) or role_data.get("contributor")
            if not person_ref or RC["id"] not in person_ref:
                continue

            person = persons_by_id.get(person_ref[RC["id"]])
            if not person:
                continue

            user = self.get_user_from_person(person)

            if role_name not in valid_roles:
                role_name = ProjectRole.Roles.contributor

            ProjectRole.objects.create(
                role=role_name,
                user=user,
                project=self.project
            )
    
    def create_record(self, graph, dataset, files, crate_path):
        created = dataset.get(RC["date_created"]) or now()
        text = self.get_record_text(graph, dataset)

        record = Record(
            project=self.project,
            collection=self.collection,
            user=self.user,
            created=created,
            imported=self.now
        )
        record.save()

        additional_props = {
            prop.get(RC["name"]): prop.get(RC["val"])
            for prop in dataset.get(RC["additional_prop"], [])
        }
        version = RecordVersion(
            record=record,
            label=dataset.get(RC["name"]) or "Untitled Record",
            text=text,
            plaintext=additional_props.get(RC["plaintext"], ""),
            created=created,
            user=self.user,
            metadata=additional_props.get("metadata", {})
        )
        version.save()

        for keyword in (dataset.get(RC["keywords"], "")).split(","):
            tag = keyword.strip()
            if tag:
                version.tags.add(tag)

        for part in dataset.get(RC["has_part"], []):
            file_id = part.get(RC["id"]) if isinstance(part, dict) else part
            file_obj = files.get(file_id)
            if file_obj:
                self.create_file(file_obj, crate_path, version)
        version.save()

    def create_file(self, file_obj, crate_path, version):
        file_id = file_obj[RC["id"]]
        file_name = file_obj.get(RC["name"]) or os.path.basename(file_id)
        file_path = join_path(crate_path, file_id)

        if not os.path.exists(file_path):
            return

        with open(file_path, "rb") as f:
            content = f.read()

        md5 = hashlib.md5(content).hexdigest()
        ct = file_obj.get(RC["encoding"], "application/octet-stream")

        rf = RecordFile.objects.filter(md5hash=md5, type=ct).first()

        if not rf:
            rf = RecordFile(
                id=str(uuid.uuid4()),
                type=ct,
                name=file_name,
                md5hash=md5,
            )

            new_file_path = join_path(content_file_path(now()), file_name)
            final_path = join_path(settings.MEDIA_ROOT, new_file_path)
            os.makedirs(os.path.dirname(final_path), exist_ok=True)

            with open(final_path, "wb") as f:
                f.write(content)

            rf.file = new_file_path
            rf.save()
        version.files.add(rf)

    @staticmethod
    def is_elnx_export(graph):
        elnx_name = None
        for entry in ROCRATE_METADATA[RC["graph"]]:
            if entry.get(RC["type"]) == RC["software"]:
                elnx_name = entry.get(RC["name"])
                break

        if elnx_name is None:
            return False

        softwares = [entry for entry in graph if entry.get(RC["type"]) == RC["software"]]
        return any(software.get(RC["name"]) == elnx_name for software in softwares)
    
    @staticmethod
    def get_elnx_project_data(root_dataset, project_data):
        additional_properties = root_dataset.get(RC["additional_prop"], [])
        props_dict = {p.get(RC["name"]): p.get(RC["val"]) for p in additional_properties}
        
        project_data["short_name"] = props_dict.get("short_name")
        project_data["description"] = props_dict.get("description")
        project_data["access"] = props_dict.get("access")

        if "status" in props_dict:
            try:
                status_obj = ProjectStatus.objects.get(name=props_dict["status"])
                project_data["status"] = status_obj
            except ProjectStatus.DoesNotExist:
                pass

        if "type" in props_dict:
            try:
                type_obj = ProjectType.objects.get(name=props_dict["type"])
                project_data["type"] = type_obj
            except ProjectType.DoesNotExist:
                pass

        if "financing_model" in props_dict:
            try:
                financing_obj = FinancingModel.objects.get(name=props_dict["financing_model"])
                project_data["financing_model"] = financing_obj
            except FinancingModel.DoesNotExist:
                pass

    @staticmethod    
    def get_user_from_person(person):
        username = person.get(RC["user_name"])
        first_name = person.get(RC["given_name"])
        last_name = person.get(RC["family_name"])

        if not any([username, first_name, last_name]):
            return None
        try:
            if username:
                return User.objects.get(username=username)
            elif first_name and last_name:
                return User.objects.get(first_name=first_name, last_name=last_name)
        except User.DoesNotExist:
            return None

    # There are multiple ways the record text can be stored    
    @staticmethod
    def get_record_text(graph, dataset):        
        def resolve_text(field):
            if isinstance(field, str):
                return field

            if not isinstance(field, dict):
                return None

            ref_id = field.get(RC["id"])
            if not ref_id:
                return None

            entry = next(
                (
                    e for e in graph
                    if e.get(RC["id"]) == ref_id and e.get(RC["type"]) == RC["text_object"]
                ),
                None
            )
            if not entry:
                return None

            text = entry.get(RC["text"])
            encoding = entry.get(RC["encoding"])

            if encoding == "text/html":
                return text
            if encoding == "text/markdown":
                return markdown.markdown(text)
            return None

        return (
            resolve_text(dataset.get(RC["text"])) or
            resolve_text(dataset.get(RC["description"])) or
            ""
        )

