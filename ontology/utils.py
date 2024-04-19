import os
import pickle
import copy
import re
import sys
import io
from urllib import parse

from django.apps import apps
from django.conf import settings
from django.utils.safestring import mark_safe

from .models import Oclass

stde = sys.stderr  # hide slow parser warning, Ain't nobody got time for that
sio = io.StringIO()
sys.stderr = sio
try:
    from owlready2 import World, Thing
    from owlready2.class_construct import Restriction, _restriction_type_2_label as RT2LABEL
    from owlready2.entity import ThingClass
except Exception:
    sys.stderr = stde
    sys.stderr.write(sio.getvalue())
    raise


sys.stderr = stde

ONTOLOGIES = {}

ontology_dir = getattr(
    settings,
    "ONTOLOGY_DIR",
    os.path.join(settings.BASE_DIR, "ontologies")
)

if not os.path.exists(ontology_dir):
    os.mkdir(ontology_dir)


def get_ontologies(suppress_errors=False):
    # for name, o in apps.get_app_config("ontology").ontologies.items():
    for name, o in getattr(settings, "ONTOLOGIES", {}).items():
        try:
            yield get_ontology(name)
        except Exception as e:
            print(name, e)
            if not suppress_errors:
                raise


def get_ontology(name):
    # app_cfg = apps.get_app_config("ontology")
    # ont = app_cfg.ontologies[name]
    ont = getattr(settings, "ONTOLOGIES", {}).get(name)
    if name not in ONTOLOGIES:
        if ont["file"].lower().startswith("http"):
            filepath = ont["file"]
        else:
            filepath = os.path.join(ontology_dir, ont["file"])
        ontology = load_ontology(name, filepath, ont.get("construct_subclass", False))
        ONTOLOGIES[name] = ontology
    else:
        ontology = ONTOLOGIES[name]

    return {
        "ontology": ontology,
        "name": name,
        "label": ont.get("label", name),
        "subsets": ont.get("subsets", {}),
        "accession": ont.get("accession", lambda x: None),
        "synonyms": ont.get("synonyms", []),
        "is_accession": ont.get("is_accession") or (lambda x: False),
        "definition": ont.get("definition", []),
        "special_fields": ont.get("special_fields", lambda node: None),
    }


def _get_roots(world):
    res = []
    for c in Thing.subclasses(world=world):
        isa = c.is_a
        if (
            len(isa) == 1 and isa[0] is Thing and (
                node_has_children(c) and c.deprecated.first() is not True
            )
        ):
            res.append(c.iri)
    return res


def load_ontology(name, filepath, construct_subclass=False):
    """
    Get ontology from local or web-hosted owl file and save it as 'World' i.e.
    SQLite DB

    @name - str: local ontology name ID
    @filepath - str: path or URL of the OWL file
    @construct_subclass - set: What constructs to consider as subclass e.g. {'some'}
    """
    if not os.path.exists(filepath) and not filepath.lower().startswith("http"):
        raise Exception("Ontology file '{}' does not exist".format(filepath))

    # app_cfg = apps.get_app_config("ontology")

    # cache_dir = os.path.join(app_cfg.path, "ontologies", "cache")
    cache_dir = os.path.join(ontology_dir, "cache")
    if not os.path.exists(cache_dir):
        os.mkdir(cache_dir)

    # Make separate world for each ontology. Caused some problems when all were in one
    world = World(filename=os.path.join(cache_dir, "{}.sqlite".format(name)), exclusive=False)

    # if ontology is not loaded, get if from file
    if not world.ontologies:
        world.get_ontology(filepath).load()
        world.get_ontology("http://anonymous/")
        world.save()

    # also cache root(s) to improve performance
    cache_filepath = os.path.join(cache_dir, "{}_cache.pickle".format(name))
    world._construct_subclass = construct_subclass
    if not os.path.exists(cache_filepath):
        cache = {
            "root": _get_roots(world),
        }
        with open(cache_filepath, "wb") as w:
            pickle.dump(cache, w, -1)
    else:
        with open(cache_filepath, "rb") as r:
            cache = pickle.load(r)
    world._root_nodes = [world[x] for x in set(cache["root"])]
    return world


def get_class(ontology, c):
    res = ontology[c]
    if res is None:
        res = ontology.search_one(id=c)
    if res is None:
        raise Exception("Class '{}' not found".format(c))
    return res


def get_synonyms(ontology, node):
    syn_attrs = ["hasExactSynonym", "IAO_0000118"]
    syn_attrs.extend(ontology.get("synonyms", []))
    syns = []
    for sa in syn_attrs:
        for s in getattr(node, sa, []):
            syns.append(s)
    return syns


def get_ancestors(node, root=None):
    """
    Get all unique paths to ontology root(s) of given node

    @node - OwlreadyNode
    @root - OwlreadyNode or None: root node
    """
    paths = []

    def _expand(lst):
        ln = lst[0]
        parents = [x[1] for x in get_parents(ln)]

        if parents:
            for ep in parents[1:]:
                lst_copy = copy.copy(lst)
                if ep in lst_copy:  # circular hierarchy
                    return
                if root == ep:
                    paths.append(lst_copy)
                else:
                    lst_copy.insert(0, ep)
                    _expand(lst_copy)

            parent = parents[0]
            if parent in lst:  # circular hierarchy
                return

            if parent == root:
                paths.append(lst)
            else:
                lst.insert(0, parent)
                _expand(lst)
        else:
            if root is None:
                paths.append(lst)

    _expand([node])

    tuple_res = [tuple(x) for x in paths]

    res = [list(x) for x in tuple_res]

    return res


def get_descendants(node):
    """
    Get all of node's descendants

    @node - OwlreadyNode
    """
    res = set([node])

    def walk(n):
        for ch in get_children(n):
            if ch not in res:
                res.add(ch)
                walk(ch)

    walk(node)
    return res


def node_has_children(node):
    """
    Return whether the node has children (is branch) or not (is leaf)

    @node - OwlreadyNode
    """
    return len(get_children(node)) > 0


def get_parents(node):
    """
    Calls node.is_a and exclude Restriction objects and owl.Thing root class

    @node - OwlreadyNode
    """
    res = []
    csc = node.namespace.world._construct_subclass
    for p in node.is_a:
        if p is Thing:
            continue
        elif isinstance(p, ThingClass):
            # scres.append(("class", p))
            res.append(("class", p))
        if csc:
            if isinstance(p, Restriction):
                if csc is True or RT2LABEL.get(p.type) in csc:
                    pval = p.value
                    res.append((p.property.label.first(), pval))
    return res


def get_children(node):
    """
    @node - OwlreadyNode
    """
    res = []
    csc = node.namespace.world._construct_subclass
    for subclass in node.subclasses():
        res.append(subclass)
    if csc:
        for construct in node.constructs():
            if all([
                isinstance(construct, Restriction),
                (csc is True or RT2LABEL.get(construct.type) in csc)
            ]):
                for sc in construct.subclasses():
                    res.append(sc)
    return res


NCBI_URL = "https://www.ncbi.nlm.nih.gov"

ID2LINK = [
    (re.compile(r"DOI:(.+)"), "http://dx.doi.org/{}"),
    (re.compile(r"PubMed:(\d+)"), f"{NCBI_URL}/pubmed/{{}}"),
    (re.compile(r"NCBI_TaxID:(\d+)"), f"{NCBI_URL}/Taxonomy/Browser/wwwtax.cgi?lvl=0&id={{}}"),
    (re.compile(r"Wikidata:(.+)"), "https://www.wikidata.org/wiki/{}"),
    (re.compile(r"CLO:(CLO_\d+)"), "http://purl.obolibrary.org/obo/{}"),
]

URL_PATTERN = re.compile(
    r"(https?:\/\/(?:www\.)?[-a-zA-Z0-9@:%._\+~#=]{2,256}"
    r"\.[a-z]{2,6}\b(?:[-a-zA-Z0-9@:%_\+.~#?&//=]*))"
)


def url2link(text):
    """
    Detects URL in text and make active HTML links
    """
    return mark_safe(URL_PATTERN.sub(r"<a target='_blank' href='\1'>\1</a>", text))


def dbxref_url(value):
    # translate at least some DB refs to links
    for pattern, template in ID2LINK:
        match = pattern.match(value)
        if match:
            return mark_safe(
                f"<a target='_blank' href='{template.format(match.group(1))}'>{value}</a>"
            )
    if isinstance(value, str) and URL_PATTERN.match(value):
        return url2link(value)


def process_property(prop, value):
    """
    Process property for view
    """
    if prop.name == "hasDbXref":
        pprop = dbxref_url(value)
        if pprop:
            return pprop

    elif isinstance(value, ThingClass):
        return {
            "type": prop.label.first(),
            "id": parse.quote(value.iri),
            "label": value.label.first() or value.iri,
        }
    elif isinstance(value, str):
        return value


def serialize_node(node, children=False, opened=False, selected=False):
    labels = node.label
    if labels:
        label = labels.first()
    else:
        label = node.id.first()
        if not label:
            label = node.iri
    return {
        "name": label,
        "children": children,
        "opened": opened,
        "checked": False,
        "selected": selected,
        "node_id": node.iri,
    }


def get_root_class(ontology_name, subset):
    ont = get_ontology(ontology_name)
    ontology = ont["ontology"]
    if subset is not None:
        return get_class(ontology, ont["subsets"][subset])
    else:
        return None


def get_node(ontology_name, node_id=None, subset=None,):
    ont = get_ontology(ontology_name)
    ontology = ont["ontology"]

    root_class = get_root_class(ontology_name, subset)
    if node_id is None:
        if root_class is None:
            children = ontology._root_nodes
        else:
            children = get_children(root_class)
    else:
        node = ontology[node_id]
        children = []
        for c in get_children(node):
            children.append(c)
    res = []
    for child in children:
        has_children = node_has_children(child)
        res.append(serialize_node(child, has_children))
    res.sort(key=lambda x: x["name"])

    return {
        "children": res,
    }


def get_node_path(node_list, ontology):
    node_list = copy.copy(node_list)
    n0 = node_list.pop(0)
    if n0 == "_ROOT":
        children = ontology._root_nodes
    else:
        children = get_children(n0)

    res = []

    for ch in children:
        opened = selected = False
        if node_list and ch.iri == node_list[0].iri:
            if len(node_list) == 1:
                selected = True
                chch = node_has_children(ch)
            else:
                opened = True
                chch = get_node_path(node_list, ontology)
        else:
            chch = node_has_children(ch)
        res.append(serialize_node(ch, chch, opened, selected))
    res.sort(key=lambda x: x["name"])
    return res


def get_tree(ontology_name, node_id, subset=None):
    ont = get_ontology(ontology_name)
    ontology = ont["ontology"]
    root_class = get_root_class(ontology_name, subset)
    parentss = get_ancestors(get_class(ontology, node_id), root_class)
    parentss.sort(key=len)
    if parentss:
        ppath = parentss[0]
        if root_class is None:
            ppath.insert(0, "_ROOT")
        else:
            ppath.insert(0, root_class)
        return {
            "tree": get_node_path(ppath, ontology)
        }

    return None


def serialize_term(ontology_name, node_id):
    ont_cfg = get_ontology(ontology_name)
    ontology = ont_cfg["ontology"]
    node = get_class(ontology, node_id)
    in_nodes = None

    parents = []

    for ptype, p in get_parents(node):
        if in_nodes and p not in in_nodes:  # is outside current sub-ontology
            continue
        try:
            parents.append({
                "label": p.label.first(),
                "id": parse.quote(p.iri),
                "type": ptype,
            })
        except Exception:
            pass

    props = {}
    relations = {}

    try:
        for prop in node.get_class_properties():
            plabel = prop.label
            if plabel:
                # plabel.sort(key=len)
                plabel = plabel[0]
            else:
                plabel = prop.name
            vals = getattr(node, prop.name)
            pvals = []
            for v in vals:
                pv = process_property(prop, v)
                # print(v, pv)
                if pv:
                    if isinstance(pv, dict) and pv.get("type"):
                        tp = pv["type"]
                        if prop not in relations:
                            relations[tp] = []
                        relations[tp].append(pv)
                    else:
                        pvals.append(pv)
            if pvals:
                props[plabel] = pvals
    except Exception:
        props["label"] = node.label
    # print(node)
    # for dbxr in getattr(node, "hasDbXref", []):
    #     print(dbxref_url(dbxr))

    if relations:
        relations = [(k, v) for k, v in relations.items()]
        relations.sort()
    else:
        relations = None
    nodeid = node.iri
    try:
        ocl = Oclass.objects.get(iri=node.iri, ontology=ontology_name)
        if ocl.cid:
            nodeid = ocl.cid
    except Oclass.DoesNotExist:
        pass

    nodeid = url2link(nodeid)
    res = {
        "name": ontology_name,
        "parents": parents,
        "relations": relations,
        "props": props,
        "nodeid": nodeid,
        "synonyms": get_synonyms(ont_cfg, node)
        # "url_params": url_params,
    }

    res_u = {}
    for attr in ["label", "definition"]:
        # print(attr, ont_cfg)
        if attr in props and props[attr]:
            res_u[attr] = props.pop(attr)[0]
        elif attr in ont_cfg:
            for alt_attr in ont_cfg[attr]:
                if alt_attr in props and props[alt_attr]:
                    res_u[attr] = str(props.pop(alt_attr)[0])
                    break

    res.update(res_u)
    res["special"] = ont_cfg["special_fields"](node)

    return res
