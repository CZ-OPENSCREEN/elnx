import os
import re
import json
import tempfile

from api.renderers import encode


def json_dir2data(datadir):
    res = {}
    lists = {}
    dirpath = os.path.join(tempfile.gettempdir(), datadir)
    files = os.listdir(dirpath)
    files.sort()
    list_pattern = re.compile(r"_list_(\d+)_(.*)")
    for f in files:
        fn, ext = os.path.splitext(f)
        if ext.lower() == ".json":
            fpath = os.path.join(dirpath, f)
            data = None
            with open(fpath, "r") as r:
                data = json.load(r)
            m = list_pattern.match(fn)
            if m:
                fi, fn = m.groups()
                if fn not in lists:
                    lists[fn] = []
                lists[fn].append((int(fi), data))
            else:
                res[fn] = data
    for ln, ld in lists.items():
        ld.sort(key=lambda x: x[0])
        res[ln] = map(lambda x: x[1], ld)
    return res


class ScreenxEncoder(json.JSONEncoder):

    def default(self, obj):
        ret = encode(obj)
        if ret:
            return ret

        return json.JSONEncoder.default(self, obj)


def dumps(obj):
    return json.dumps(obj, cls=ScreenxEncoder)
