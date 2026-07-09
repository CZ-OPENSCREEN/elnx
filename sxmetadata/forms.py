import json

from django import forms
from django.core.exceptions import ValidationError
from django.forms.fields import JSONString


class MetadataField(forms.JSONField):

    def to_python(self, value):
        converted = super().to_python(value)
        if isinstance(converted, JSONString):
            # return converted  # in this case it data are not very good
            return ValidationError(value)
        else:
            for idx in tuple(converted.keys()):
                template = converted[idx]
                if not template["data"]:
                    del converted[idx]
                else:
                    del converted[idx]["id"]
                    del converted[idx]["pk"]
                    del converted[idx]["_label"]
                    # del converted[idx]["user"]
                    del converted[idx]["created"]
                    del converted[idx]["objecttype"]
            return converted
