from django.apps import AppConfig
try:
    from screenx.apps import ScreenxURLsAutohook
except ImportError:
    ScreenxURLsAutohook = AppConfig

# import re

# COMMON_ACCESSION = re.compile(r"[A-Za-z]+:\d+")
# EFO_ACCESSION = re.compile(r".*?(EFO_\d+)")


# def hash_split(node_id):
#     return node_id.split("#")[1]


# def bao_accession(node_id):
#     if "#" in node_id:
#         return hash_split(node_id)
#     elif "NCBITaxon" in node_id:
#         return node_id.split("/")[-1]
#     elif COMMON_ACCESSION.match(node_id):
#         return node_id
#     else:
#         match = EFO_ACCESSION.match(node_id)
#         if match:
#             return match.group(1)
#         else:
#             raise Exception("Getting accession from id '{}' failed".format(node_id))
class OntologyConfigURLs(ScreenxURLsAutohook):
    name = 'ontology'
    prefix = "ontology/"


class OntologyConfig(AppConfig):
    name = 'ontology'
    default = True
    """
    ontologies structure:

    "ontology_name": {
        "label": "Ontology label", [mandatory]
        "file": "ontology file", [mandatory] either URL or local file in ontology/ontologies dir
        "subsets": { [Optional] predefined subsets for better performance
            "subset_name": "parent_node_iri",
        },
        "accession": callable(node_id), [Optional] generate alternative ID from IRI
        "construct_subclass": iterable, [Optional] what construct relations to use for hierarchy
        "synonyms": iterable, [Optiona] what other property to use for synonyms

    }

    """

    # !!!!!!!!!!!!!!!!!! MOVED TO settings.ONTOLOGIES

    # ontologies = {
    #     "bao": {
    #         "label": "BioAssayOntology",
    #         "file": "http://www.bioassayontology.org/bao/bao_complete.owl",
    #         "subsets": {
    #             "bioassay": "http://www.bioassayontology.org/bao#BAO_0000015",
    #             "bioassay_setting": "http://www.bioassayontology.org/bao#BAO_0020005",
    #             "bioassay_type": "http://www.bioassayontology.org/bao#BAO_0000008",
    #             "assay_design": "http://www.bioassayontology.org/bao#BAO_0002202",
    #             "assay_stage": "http://www.bioassayontology.org/bao#BAO_0000029",
    #             "assay_support": "http://www.bioassayontology.org/bao#BAO_0002429",
    #             "cellular_component": "http://purl.obolibrary.org/obo/GO_0005575",
    #             "organism": "http://www.bioassayontology.org/bao#BAO_0000551",
    #             "physical_detection_method": "http://www.bioassayontology.org/bao#BAO_0000035",
    #             "detection_instrument": "http://www.bioassayontology.org/bao#BAO_0000697",
    #             "endpoint": "http://www.bioassayontology.org/bao#BAO_0000179",
    #             "unit": "http://www.bioassayontology.org/bao#BAO_0000077",
    #             "concentration_unit": "http://purl.obolibrary.org/obo/UO_0000051",
    #             "time_unit": "http://purl.obolibrary.org/obo/UO_0000003",
    #             "assay_format": "http://www.bioassayontology.org/bao#BAO_0003113"
    #         },
    #         "accession": bao_accession,
    #     },
    #     "brenda": {
    #         "label": "BRENDA",
    #         "file": "https://www.ebi.ac.uk/ols/ontologies/bto/download",
    #         "construct_subclass": {'some'},
    #         "subsets": {
    #             "root": "http://purl.obolibrary.org/obo/BTO_0000000",
    #         }
    #     },
    #     "go_chembl": {
    #         "label": "Chembl Drug Target subset",
    #         "file": "http://current.geneontology.org/ontology/subsets/goslim_chembl.owl",
    #     },
    #     "unit": {
    #         "file": "http://purl.obolibrary.org/obo/uo.owl",
    #         "label": "Units of Measurement Ontology",
    #     },
    #     "cellosaurus": {
    #         "file": "cellosaurus.owl",
    #         "label": "Cellosaurus - a knowledge resource on cell lines",
    #         "construct_subclass": {'some'},
    #         "synonyms": {'hasRelatedSynonym'},
    #         # "accession": hash_split
    #     },
    #     "ncbitaxon": {
    #         "label": "NCBI Taxon",
    #         # "file": "http://ontologies.berkeleybop.org/ncbitaxon.owl",
    #         "file": "http://purl.obolibrary.org/obo/ncbitaxon.owl",
    #         "accession": lambda x: x.split("/")[-1]
    #     },
    #     "reactome": {
    #         "label": "Reactome",
    #         "file": "reactome.owl",
    #     },
    #     "openscreen": {
    #         "label": "Openscreen",
    #         "file": "openscreen.owl",
    #     },

    # }
