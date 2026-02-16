# ==================================
# Zenodo
# ==================================
# Constants for Zenodo integration
# source: https://developers.zenodo.org/#representation

ZENODO_UPLOAD_TYPES = [
    ("publication", "Publication"),
    ("poster", "Poster"),
    ("presentation", "Presentation"),
    ("dataset", "Dataset"),
    ("image", "Image"),
    ("video", "Video"),
    ("software", "Software"),
    ("lesson", "Lesson"),
    ("physicalobject", "Physical Object"),
    ("other", "Other"),
]

ZENODO_ACCESS_RIGHTS = [
    ("open", "Open"),
    ("embargoed", "Embargoed"),
    ("restricted", "Restricted"),
    ("closed", "Closed"),
]

ZENODO_PUBLICATION_TYPES = [
    ("annotationcollection", "Annotation collection"),
    ("datamanagementplan", "Data management plan"),
    ("deliverable", "Project deliverable"),
    ("milestone", "Project milestone"),
    ("proposal", "Proposal"),
    ("softwaredocumentation", "Software documentation"),
    ("taxonomictreatment", "Taxonomic treatment"),
    ("article", "Journal article"),
    ("book", "Book"),
    ("section", "Book section"),
    ("conferencepaper", "Conference paper"),
    ("patent", "Patent"),
    ("preprint", "Preprint"),
    ("report", "Report"),
    ("thesis", "Thesis"),
    ("technicalnote", "Technical note"),
    ("workingpaper", "Working paper"),
    ("other", "Other"),
]

ZENODO_IMAGE_TYPES = [
    ("figure", "Figure"),
    ("plot", "Plot"),
    ("diagram", "Diagram"),
    ("photo", "Photo"),
    ("drawing", "Drawing"),
    ("other", "Other"),
]

ZENODO_EXTRA_METADATA = [
    { "value": "keywords", "label": "Keywords", "type": "list, string" },
    { "value": "doi", "label": "DOI", "type": "string", "description": "Digital Object Identifier. If provided, must be valid (e.g., 10.5281/zenodo.1234567). If left empty, Zenodo will assign a DOI." },
    # { "value": "preserve_doi", "label": "Preserve DOI", "type": "boolean" },
    # { "value": "notes", "label": "Notes", "type": "string" },
    # { "value": "related_identifiers", "label": "Related identifiers", "type": "list, dict" },
    # { "value": "contributors", "label": "Contributors", "type": "list, dict" },
    # { "value": "references", "label": "References", "type": "list, string" },
    # { "value": "communities", "label": "Communities", "type": "list, dict" },
    # { "value": "grants", "label": "Grants", "type": "list, dict" },
    # { "value": "journal_title", "label": "Journal title", "type": "string" },
    # { "value": "journal_volume", "label": "Journal volume", "type": "string" },
    # { "value": "journal_issue", "label": "Journal issue", "type": "string" },
    # { "value": "journal_pages", "label": "Journal pages", "type": "string" },
    # { "value": "conference_title", "label": "Conference title", "type": "string" },
    # { "value": "conference_dates", "label": "Conference dates", "type": "string" },
    # { "value": "conference_acronym", "label": "Conference acronym", "type": "string" },
    # { "value": "conference_place", "label": "Conference place", "type": "string" },
    # { "value": "conference_url", "label": "Conference URL", "type": "string" },
    # { "value": "conference_session", "label": "Conference session", "type": "string" },
    # { "value": "conference_session_part", "label": "Conference session part", "type": "string" },
    # { "value": "imprint_publisher", "label": "Imprint publisher", "type": "string" },
    # { "value": "imprint_isbn", "label": "Imprint ISBN", "type": "string" },
    # { "value": "imprint_place", "label": "Imprint place", "type": "string" },
    # { "value": "partof_title", "label": "Part of title", "type": "string" },
    # { "value": "partof_pages", "label": "Part of pages", "type": "string" },
    # { "value": "thesis_supervisors", "label": "Thesis supervisors", "type": "list, dict" },
    # { "value": "thesis_university", "label": "Thesis university", "type": "string" },
    # { "value": "subjects", "label": "Subjects", "type": "list, dict" },
    { "value": "version", "label": "Version", "type": "string", "description": "Version of the resource. The suggested format is a semantically versioned tag (e.g., 2.1.5)." },
    # { "value": "language", "label": "Language", "type": "string" },
    # { "value": "locations", "label": "Locations", "type": "list, dict" },
    # { "value": "dates", "label": "Dates", "type": "list, dict" },
    { "value": "method", "label": "Method", "type": "string", "description": "The methodology employed for the study. Free text form." },
]

# ==================================
# RO-CRATE
# ==================================
# Official terms for the ro-crate-metadata.json file in ELN format
# source: https://www.researchobject.org/ro-crate/

import datetime

ROCRATE = {
    "id": "@id",
    "type": "@type",
    "graph": "@graph",

    "dataset": "Dataset",
    "role": "Role",
    "person": "Person",
    "file": "File",
    "text_object": "TextObject",
    "coll": "Collection",
    "prop_val": "PropertyValue",
    "software": "SoftwareApplication",

    "contributor": "contributor",
    "license": "license",
    "date_pub": "datePublished",

    "name": "name",
    "description": "description",
    "date_created": "dateCreated",
    "keywords": "keywords",
    "has_part": "hasPart",
    "encoding": "encodingFormat",
    "text": "text",
    "plaintext": "plaintext",
    "additional_prop": "additionalProperty",
    "about": "about",
    "author": "author",

    "val": "value",

    "sha256": "sha256",

    "role_name": "roleName",

    "user_name": "userName",
    "given_name": "givenName",
    "family_name": "familyName",

    "url": "url"
}

ROCRATE_METADATA = {
    "@context": "https://w3id.org/ro/crate/1.2/context",
    ROCRATE["graph"]: [
        {
            ROCRATE["id"]: "ro-crate-metadata.json",
            ROCRATE["type"]: "CreativeWork",
            "conformsTo": {ROCRATE["id"]: "https://w3id.org/ro/crate/1.2"
            },
            ROCRATE["about"]: {ROCRATE["id"]: "./"},
            "sdPublisher": {
                ROCRATE["id"]: "https://www.openscreen.cz/"
            },
            "instrument": {
                ROCRATE["id"]: "https://elnx.org/"
            },
            ROCRATE["date_created"]: datetime.datetime.now().isoformat()
        },
        {
            ROCRATE["id"]: "https://www.openscreen.cz/",
            ROCRATE["type"]: "Organization",
            ROCRATE["name"]: "CZ-OPENSCREEN",   
            ROCRATE["description"]: "CZ-OPENSCREEN is a state-of-the-art infrastructure for chemical biology and genetics offering open access to potential users. Our mission is to identify new molecular probes and to develop new tools for the research of chemical compounds – candidates for the development of new potential therapeutics.", 
            ROCRATE["url"]: "https://www.openscreen.cz/"            
        },
        {
            ROCRATE["id"]: "https://elnx.org/",
            ROCRATE["type"]: ROCRATE["software"],
            ROCRATE["name"]: "ELNX",
            ROCRATE["description"]: "ELNX is a universal electronic laboratory notebook (ELN) designed for seamless integration into your everyday work routine with user-friendliness in mind.",
            ROCRATE["url"]: "https://elnx.org/"
        }
    ]
}
