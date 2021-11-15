from datetime import datetime

from rest_framework.renderers import JSONRenderer
from rest_framework.utils.encoders import JSONEncoder

from rdkit import Chem


def encode(obj):
    if isinstance(obj, Chem.Mol):
        return Chem.MolToSmiles(obj)
    if isinstance(obj, datetime):
        return obj.isoformat()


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
