from datetime import datetime

from django.forms.models import ModelChoiceIteratorValue
from django.utils.functional import Promise

from rest_framework.renderers import JSONRenderer
from rest_framework.utils.encoders import JSONEncoder
from screenx.models import ScreenxModel

try:
    from rdkit import Chem
except ImportError:
    Chem = None


def encode(obj):
    if Chem and isinstance(obj, Chem.Mol):
        return Chem.MolToSmiles(obj), True
    if isinstance(obj, datetime):
        return obj.isoformat(), True
    if isinstance(obj, ModelChoiceIteratorValue):
        return obj.value, True
    if isinstance(obj, ScreenxModel):
        return obj.id, True
    if isinstance(obj, Promise):  # proper casting of Django lazy objects
        return obj._proxy____cast(), True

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
