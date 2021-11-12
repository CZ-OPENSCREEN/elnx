from rest_framework.renderers import JSONRenderer
from rest_framework.utils.encoders import JSONEncoder

from rdkit import Chem


class ScreenxJSONEncoder(JSONEncoder):

    def default(self, obj):
        if isinstance(obj, Chem.Mol):
            return Chem.MolToSmiles(obj)
        return super().default(obj)


class ScreenxJSONRenderer(JSONRenderer):

    encoder_class = ScreenxJSONEncoder
