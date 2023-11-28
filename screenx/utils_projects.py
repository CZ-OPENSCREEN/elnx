from django.apps import apps
from django.urls import reverse_lazy

TABLE_FIELDS = {
    "name": {
        "label": "Name",
        "name": "name",
        # "component": "screenx/components/browse/LinkField",
        "component": "LinkField",
        "componentAttrs": {"class": "text-weight-bold"},
    },

    "finmodel": {
        "label": "Financing model",
        "name": "financing_model",
        # "component": "screenx/components/browse/ObjectField",
        "component": "ObjectField",
        "componentAttrs": {},
    },

    "fund": {
        "label": "Funds",
        "name": "funds",
        # "component": "screenx/components/browse/FundField",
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
        # "component": "screenx/components/browse/ObjectField",
        "component": "ObjectField",
        "componentAttrs": {},
    },

    "screener": {
        "label": "Users",
        "name": "screeners",
        "component": "UserField",
        # "componentAttrs": {"roles": ["screener"]}
        "componentAttrs": {"clickAction": "filter"}
    },
}


PROJECT_ACTION_LINKS = []
if "curves" in apps.app_configs:
    PROJECT_ACTION_LINKS.append(
        ("Curves report", reverse_lazy("curves:report"), "fa fa-chart-bar")
    )
