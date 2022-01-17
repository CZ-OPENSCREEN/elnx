from datetime import datetime

from django.forms.models import ModelChoiceIteratorValue

from rest_framework.renderers import JSONRenderer
from rest_framework.utils.encoders import JSONEncoder

from rdkit import Chem


def encode(obj):
    if isinstance(obj, Chem.Mol):
        return Chem.MolToSmiles(obj)
    if isinstance(obj, datetime):
        return obj.strftime("%Y-%m-%d %H:%M")
    if isinstance(obj, ModelChoiceIteratorValue):
        return obj.value


class ScreenxTypesMixin(object):

    def default(self, obj):
        ret = encode(obj)
        if ret:
            return ret
        return super().default(obj)


class ScreenxJSONEncoder(ScreenxTypesMixin, JSONEncoder):
    pass


class ScreenxJSONRenderer(JSONRenderer):

    encoder_class = ScreenxJSONEncoder
