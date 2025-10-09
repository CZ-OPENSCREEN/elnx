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
    ("taxnomictreatment", "Taxonomic treatment"),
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