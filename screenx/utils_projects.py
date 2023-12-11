from django.apps import apps
from django.urls import reverse_lazy

TABLE_FIELDS = {
    "name": {
        "label": "Project",
        "name": "name",
        "component": "ProjectNameField",
        "componentAttrs": {"class": "text-weight-bold"},
    },

    "finmodel": {
        "label": "Financing model",
        "name": "financing_model",
        "component": "ObjectField",
        "componentAttrs": {},
    },

    "fund": {
        "label": "Funds",
        "name": "funds",
        "component": "FundField",
        "componentAttrs": {},
    },

    "prostatus": {
        "label": "Status",
        "name": "status",
        "component": "ObjectField",
        "componentAttrs": {},
    },

    "type": {
        "label": "Type",
        "name": "type",
        "component": "ObjectField",
        "componentAttrs": {},
    },

    "screener": {
        "label": "Users",
        "name": "screeners",
        "component": "UserField",
        "componentAttrs": {"clickAction": "filter"}
    },
}

if "sxnotebook" in apps.app_configs:
    TABLE_FIELDS["notebook"] = {
        "label": "ELN",
        "name": "notebook",
        "component": "NotebookField",
        "componentAttrs": {},
    }

    TABLE_FIELDS["notebook_dates"] = {
        "label": "ELN MODIFIED / SIGNED",
        "name": "notebook_dates",
        "component": "NotebookDatesField",
        "componentAttrs": {},
    }

PROJECT_ACTION_LINKS = []

if "curves" in apps.app_configs:
    PROJECT_ACTION_LINKS.append(
        ("Curves report", reverse_lazy("curves:report"), "fa fa-chart-bar")
    )
