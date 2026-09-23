from django.urls import reverse_lazy
TABLE_FIELDS = {
    "name": {
        "label": "Name",
        "name": "name",
        "component": "LinkField",
        "componentAttrs": {"class": "text-weight-bold", "url": reverse_lazy("templates:detail", args=("0000",))},
    },

    "objecttype": {
        "label": "Object Type",
        "name": "objecttype",
        "component": "ObjectField",
        "componentAttrs": {},
    },
}
