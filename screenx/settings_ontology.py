
def hash_split(node_id):
    return node_id.split("#")[1]


def bao_accession(node_id):
    if "#" in node_id:
        return hash_split(node_id)
    elif "NCBITaxon" in node_id:
        return node_id.split("/")[-1]
    else:
        return None


ONTOLOGIES = {
    "bao": {
        "label": "BioAssayOntology",
        "file": "http://www.bioassayontology.org/bao/bao_complete.owl",
        "subsets": {
            "bioassay": "http://www.bioassayontology.org/bao#BAO_0000015",
            "bioassay_setting": "http://www.bioassayontology.org/bao#BAO_0020005",
            "bioassay_type": "http://www.bioassayontology.org/bao#BAO_0000008",
            "assay_design": "http://www.bioassayontology.org/bao#BAO_0002202",
            "assay_stage": "http://www.bioassayontology.org/bao#BAO_0000029",
            "assay_support": "http://www.bioassayontology.org/bao#BAO_0002429",
            "cellular_component": "http://purl.obolibrary.org/obo/GO_0005575",
            "organism": "http://www.bioassayontology.org/bao#BAO_0000551",
            "physical_detection_method": "http://www.bioassayontology.org/bao#BAO_0000035",
            "detection_instrument": "http://www.bioassayontology.org/bao#BAO_0000697",
            "endpoint": "http://www.bioassayontology.org/bao#BAO_0000179",
            "unit": "http://www.bioassayontology.org/bao#BAO_0000077",
            "concentration_unit": "http://purl.obolibrary.org/obo/UO_0000051",
            "time_unit": "http://purl.obolibrary.org/obo/UO_0000003",
            "assay_format": "http://www.bioassayontology.org/bao#BAO_0000019"
        },
        "accession": bao_accession,
    },
    "brenda": {
        "label": "BRENDA",
        "file": "http://purl.obolibrary.org/obo/bto.owl",
        "construct_subclass": {'some'},
        "subsets": {
            "root": "http://purl.obolibrary.org/obo/BTO_0000000",
        }
    },
    # "go_chembl": {
    #     "label": "Chembl Drug Target subset",
    #     "file": "http://current.geneontology.org/ontology/subsets/goslim_chembl.owl",
    # },
    # "unit": {
    #     "file": "http://purl.obolibrary.org/obo/uo.owl",
    #     "label": "Units of Measurement Ontology",
    # },
    "cellosaurus": {
        "file": "cellosaurus.owl",
        "label": "Cellosaurus - a knowledge resource on cell lines",
        "construct_subclass": {'some'},
        "synonyms": {'hasRelatedSynonym'},
    },
    "ncbitaxon": {
        "label": "NCBI Taxon",
        "file": "http://purl.obolibrary.org/obo/ncbitaxon.owl",
        "accession": lambda x: x.split("/")[-1]
    },
    "reactome": {
        "label": "Reactome",
        "file": "reactome.owl",
    },
    "openscreen": {
        "label": "Openscreen",
        "file": "openscreen.owl",
        "subsets": {
            "assays": "http://webprotege.stanford.edu/R92SH250LPxspuVZouRGteO",
            "methods": "http://webprotege.stanford.edu/R7LWJ8rd88dZBYwAKCBEjhw",
        }
    },
}
