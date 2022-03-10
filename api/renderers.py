from datetime import datetime

from django.forms.models import ModelChoiceIteratorValue

from rest_framework.renderers import JSONRenderer
from rest_framework.utils.encoders import JSONEncoder
from screenx.models import ScreenxModel

from rdkit import Chem


def encode(obj):
    if isinstance(obj, Chem.Mol):
        return Chem.MolToSmiles(obj), True
    if isinstance(obj, datetime):
        return obj.strftime("%Y-%m-%d %H:%M"), True
    if isinstance(obj, ModelChoiceIteratorValue):
        return obj.value, True
    if isinstance(obj, ScreenxModel):
        return obj.id, True
    return None, False


class ScreenxTypesMixin(object):

    def default(self, obj):
        ret, encoded = encode(obj)
        if encoded:
            return ret
        return super().default(obj)


class ScreenxJSONEncoder(ScreenxTypesMixin, JSONEncoder):
    pass


class ScreenxJSONRenderer(JSONRenderer):

    encoder_class = ScreenxJSONEncoder
