import time
import json
import datetime
import re

from bitarray import bitarray
from bitarray.util import ba2hex

from django.http import JsonResponse
from django.views.generic import TemplateView
from django.views import View
from django.apps import apps
from django.urls import reverse, path
from django.db import models
from django.contrib.auth import authenticate, logout, login
# from sxcm import models
# from django.shortcuts import render


STATES = [("Afghanistan", 38928346, 652860, 60),("Albania", 2877797, 27400, 105),("Algeria", 43851044, 2381740, 18),("Andorra", 77265, 470, 164),("Angola", 32866272, 1246700, 26),("Antigua and Barbuda", 97929, 440, 223),("Argentina", 45195774, 2736690, 17),("Armenia", 2963243, 28470, 104),("Australia", 25499884, 7682300, 3),("Austria", 9006398, 82409, 109),("Azerbaijan", 10139177, 82658, 123),("Bahamas", 393244, 10010, 39),("Bahrain", 1701575, 760, 2239),("Bangladesh", 164689383, 130170, 1265),("Barbados", 287375, 430, 668),("Belarus", 9449323, 202910, 47),("Belgium", 11589623, 30280, 383),("Belize", 397628, 22810, 17),("Benin", 12123200, 112760, 108),("Bhutan", 771608, 38117, 20),("Bolivia", 11673021, 1083300, 11),("Bosnia and Herzegovina", 3280819, 51000, 64),("Botswana", 2351627, 566730, 4),("Brazil", 212559417, 8358140, 25),("Brunei", 437479, 5270, 83),("Bulgaria", 6948445, 108560, 64),("Burkina Faso", 20903273, 273600, 76),("Burundi", 11890784, 25680, 463),("Côte d'Ivoire", 26378274, 318000, 83),("Cabo Verde", 555987, 4030, 138),("Cambodia", 16718965, 176520, 95),("Cameroon", 26545863, 472710, 56),("Canada", 37742154, 9093510, 4),("Central African Republic", 4829767, 622980, 8),("Chad", 16425864, 1259200, 13),("Chile", 19116201, 743532, 26),("China", 1439323776, 9388211, 153),("Colombia", 50882891, 1109500, 46),("Comoros", 869601, 1861, 467),("Congo (Congo-Brazzaville)", 5518087, 341500, 16),("Costa Rica", 5094118, 51060, 100),("Croatia", 4105267, 55960, 73),("Cuba", 11326616, 106440, 106),("Cyprus", 1207359, 9240, 131),("Czechia (Czech Republic)", 10708981, 77240, 139),("Democratic Republic of the Congo", 89561403, 2267050, 40),("Denmark", 5792202, 42430, 137),("Djibouti", 988000, 23180, 43),("Dominica", 71986, 750, 96),("Dominican Republic", 10847910, 48320, 225),("Ecuador", 17643054, 248360, 71),("Egypt", 102334404, 995450, 103),("El Salvador", 6486205, 20720, 313),("Equatorial Guinea", 1402985, 28050, 50),("Eritrea", 3546421, 101000, 35),("Estonia", 1326535, 42390, 31),("Eswatini", 1160164, 17200, 67),("Ethiopia", 114963588, 1000000, 115),("Fiji", 896445, 18270, 49),("Finland", 5540720, 303890, 18),("France", 65273511, 547557, 119),("Gabon", 2225734, 257670, 9),("Gambia", 2416668, 10120, 239),("Georgia", 3989167, 69490, 57),("Germany", 83783942, 348560, 240),("Ghana", 31072940, 227540, 137),("Greece", 10423054, 128900, 81),("Grenada", 112523, 340, 331),("Guatemala", 17915568, 107160, 167),("Guinea", 13132795, 245720, 53),("Guinea-Bissau", 1968001, 28120, 70),("Guyana", 786552, 196850, 4),("Haiti", 11402528, 27560, 414),("Holy See", 801, 0, 2003),("Honduras", 9904607, 111890, 89),("Hungary", 9660351, 90530, 107),("Iceland", 341243, 100250, 3),("India", 1380004385, 2973190, 464),("Indonesia", 273523615, 1811570, 151),("Iran", 83992949, 1628550, 52),("Iraq", 40222493, 434320, 93),("Ireland", 4937786, 68890, 72),("Israel", 8655535, 21640, 400),("Italy", 60461826, 294140, 206),("Jamaica", 2961167, 10830, 273),("Japan", 126476461, 364555, 347),("Jordan", 10203134, 88780, 115),("Kazakhstan", 18776707, 2699700, 7),("Kenya", 53771296, 569140, 94),("Kiribati", 119449, 810, 147),("Kuwait", 4270571, 17820, 240),("Kyrgyzstan", 6524195, 191800, 34),("Laos", 7275560, 230800, 32),("Latvia", 1886198, 62200, 30),("Lebanon", 6825445, 10230, 667),("Lesotho", 2142249, 30360, 71),("Liberia", 5057681, 96320, 53),("Libya", 6871292, 1759540, 4),("Liechtenstein", 38128, 160, 238),("Lithuania", 2722289, 62674, 43),("Luxembourg", 625978, 2590, 242),("Madagascar", 27691018, 581795, 48),("Malawi", 19129952, 94280, 203),("Malaysia", 32365999, 328550, 99),("Maldives", 540544, 300, 1802),("Mali", 20250833, 1220190, 17),("Malta", 441543, 320, 1380),("Marshall Islands", 59190, 180, 329),("Mauritania", 4649658, 1030700, 5),("Mauritius", 1271768, 2030, 626),("Mexico", 128932753, 1943950, 66),("Micronesia", 548914, 700, 784),("Moldova", 4033963, 32850, 123),("Monaco", 39242, 1, 26337),("Mongolia", 3278290, 1553560, 2),("Montenegro", 628066, 13450, 47),("Morocco", 36910560, 446300, 83),("Mozambique", 31255435, 786380, 40),("Myanmar (formerly Burma)", 54409800, 653290, 83),("Namibia", 2540905, 823290, 3),("Nauru", 10824, 20, 541),("Nepal", 29136808, 143350, 203),("Netherlands", 17134872, 33720, 508),("New Zealand", 4822233, 263310, 18),("Nicaragua", 6624554, 120340, 55),("Niger", 24206644, 1266700, 19),("Nigeria", 206139589, 910770, 226),("North Korea", 25778816, 120410, 214),("North Macedonia", 2083374, 25220, 83),("Norway", 5421241, 365268, 15),("Oman", 5106626, 309500, 16),("Pakistan", 220892340, 770880, 287),("Palau", 18094, 460, 39),("Palestine State", 5101414, 6020, 847),("Panama", 4314767, 74340, 58),("Papua New Guinea", 8947024, 452860, 20),("Paraguay", 7132538, 397300, 18),("Peru", 32971854, 1280000, 26),("Philippines", 109581078, 298170, 368),("Poland", 37846611, 306230, 124),("Portugal", 10196709, 91590, 111),("Qatar", 2881053, 11610, 248),("Romania", 19237691, 230170, 84),("Russia", 145934462, 16376870, 9),("Rwanda", 12952218, 24670, 525),("Saint Kitts and Nevis", 53199, 260, 205),("Saint Lucia", 183627, 610, 301),("Saint Vincent and the Grenadines", 110940, 390, 284),("Samoa", 198414, 2830, 70),("San Marino", 33931, 60, 566),("Sao Tome and Principe", 219159, 960, 228),("Saudi Arabia", 34813871, 2149690, 16),("Senegal", 16743927, 192530, 87),("Serbia", 8737371, 87460, 100),("Seychelles", 98347, 460, 214),("Sierra Leone", 7976983, 72180, 111),("Singapore", 5850342, 700, 8358),("Slovakia", 5459642, 48088, 114),("Slovenia", 2078938, 20140, 103),("Solomon Islands", 686884, 27990, 25),("Somalia", 15893222, 627340, 25),("South Africa", 59308690, 1213090, 49),("South Korea", 51269185, 97230, 527),("South Sudan", 11193725, 610952, 18),("Spain", 46754778, 498800, 94),("Sri Lanka", 21413249, 62710, 341),("Sudan", 43849260, 1765048, 25),("Suriname", 586632, 156000, 4),("Sweden", 10099265, 410340, 25),("Switzerland", 8654622, 39516, 219),("Syria", 17500658, 183630, 95),("Tajikistan", 9537645, 139960, 68),("Tanzania", 59734218, 885800, 67),("Thailand", 69799978, 510890, 137),("Timor-Leste", 1318445, 14870, 89),("Togo", 8278724, 54390, 152),("Tonga", 105695, 720, 147),("Trinidad and Tobago", 1399488, 5130, 273),("Tunisia", 11818619, 155360, 76),("Turkey", 84339067, 769630, 110),("Turkmenistan", 6031200, 469930, 13),("Tuvalu", 11792, 30, 393),("Uganda", 45741007, 199810, 229),("Ukraine", 43733762, 579320, 75),("United Arab Emirates", 9890402, 83600, 118),("United Kingdom", 67886011, 241930, 281),("United States of America", 331002651, 9147420, 36),("Uruguay", 3473730, 175020, 20),("Uzbekistan", 33469203, 425400, 79),("Vanuatu", 307145, 12190, 25),("Venezuela", 28435940, 882050, 32),("Vietnam", 97338579, 310070, 314),("Yemen", 29825964, 527970, 56),("Zambia", 18383955, 743390, 25),("Zimbabwe", 14862924, 386850, 38)]


class Login(View):

    def post(self, req):
        username = req.POST["username"]
        password = req.POST["password"]
        user = authenticate(req, username=username, password=password)
        if user:
            login(req, user)
        return JsonResponse({
            "result": user is not None,
        })

    def get(self, req):
        logout(req)
        return JsonResponse({
            "result": True,
        })


def search(req):
    q = req.GET["q"]
    if q == "__ALL__":
        res = STATES
    else:
        res = []
        for s in STATES:
            if q.lower() in s[0].lower():
                res.append(s)
        time.sleep(1)
    return JsonResponse({
        "results": res,
    })


class Tree(TemplateView):

    template_name = "tree.html"

    def get_context_data(self, **kwargs):

        context = super().get_context_data(**kwargs)
        id_list = list(range(1, 10))
        ids = {1, 3, 4, 7}
        # arr = [False for x in range(len(id_list) % 8)]
        arr = [x in ids for x in id_list]
        print(arr)
        arr.extend([False for x in range(4 - (len(arr) % 4))])
        print(arr)

        arr.reverse()
        ba = bitarray(arr)
        context["bits"] = json.dumps(f"0x{ba2hex(ba)}")
        # context["bits"] = json.dumps(f"0x4d")
        context["bundle"] = "tree"
        return context


# def browsing_api(req, app, model, command):
#     app = apps.get_app_config(app)
#     model = app.get_model(model)
#     if command == "ids":
#         ids = model.objects.all().values_list("pk", flat=True).order_by("pk")
#         return JsonResponse({
#             "ids": list(ids),
#         })


class Browse(TemplateView):

    template_name = "browse.html"
    bundle = "browse"
    model = None
    app_namespace = None
    row_component = None
    filters = {
        "structure": None
    }

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["bundle"] = self.bundle
        context["browseCfg"] = json.dumps({
            "idlist": reverse(f"{self.app_namespace}:idlist"),
            "getObjects": reverse(f"{self.app_namespace}:get-objects"),
            "rowComponent": self.row_component,
            "getFilters": reverse(f"{self.app_namespace}:get-filters"),
            "filter": reverse(f"{self.app_namespace}:filter", args=("0000", )),
        })

        return context

    @classmethod
    def get_ids(cls):
        return cls.model.objects.all().values_list("pk", flat=True).order_by("pk")

    @classmethod
    def idlist(cls, req):
        return JsonResponse({
            "ids": list(cls.get_ids()),
        })

    @classmethod
    def urls(cls):
        return [
            path("", cls.as_view(), name="browse"),
            path("objects", cls.get_objects, name="get-objects"),
            path("idlist", cls.idlist, name="idlist"),
            path("filter/<str:name>", cls.filter, name="filter"),
            path("filters", cls.list_filters, name="get-filters"),
        ]

    @classmethod
    def get_objects_post(cls, objects):
        pass

    @classmethod
    def get_objects(cls, req):
        res = []
        ids = req.GET.getlist("ids[]")
        for obj in cls.model.objects.filter(pk__in=ids).select_related():
            res.append(obj.as_json())
        cls.get_objects_post(res)
        return JsonResponse({
            "objects": res,
        })

    @classmethod
    def get_filters(cls):
        filters = cls.default_filters()
        filters.update(cls.filters)
        return {k: v for k, v in filters.items() if v is not None}

    @classmethod
    def list_filters(cls, req):
        flist = list(cls.get_filters().values())
        flist.sort(key=lambda f: f["label"])
        return JsonResponse({
            "filters": [
                {
                    k: v for k, v in f.items()
                    if k != "filter"
                } for f in flist
            ]
        })

    @classmethod
    def default_filters(cls):
        res = {}
        strings = (models.CharField, models.TextField)
        numbers = (models.IntegerField, models.FloatField)
        dates = (models.DateTimeField, models.DateField)
        for field in cls.model._meta.fields:
            ftype, fc, extra = None, None, {}
            if isinstance(field, strings):
                ftype = "str"
                fc = cls.filter_attr_string
            elif isinstance(field, numbers):
                ftype = "num"
                fc = cls.filter_attr_num
            elif isinstance(field, models.ForeignKey):
                ftype = "fk"
                model = field.related_model
                extra["model"] = f"{model._meta.app_label}.{model._meta.model_name}"
                fc = cls.filter_fk
            elif isinstance(field, dates):
                ftype = "date"
                fc = cls.filter_attr_date

            fr = {
                "name": field.name,
                "label": field.verbose_name,
                "type": ftype,
                "filter": cls.filter_factory(fc, field.name)
            }
            fr.update(extra)
            res[field.name] = fr

        return res

    @staticmethod
    def filter_factory(fc, attr):
        def ret(**kwargs):
            return fc(attr, **kwargs)
        return ret

    @classmethod
    def filter_attr_string(cls, attr, value, mode="contains", **kwargs):
        return cls.model.objects.filter(**{
            f"{attr}__i{mode}": value
        }).values_list("pk", flat=True)

    @classmethod
    def filter_attr_num(cls, attr, value, value2=None, mode="exact", **kwargs):
        if mode == "range":
            f = {
                f"{attr}__gte": value,
                f"{attr}__lte": value2,
            }
        else:
            f = {
                f"{attr}__{mode}": value
            }
        return cls.model.objects.filter(**f).values_list("pk", flat=True)

    @classmethod
    def filter_fk(cls, attr, pk, **kwargs):
        return cls.model.objects.filter(**{attr: pk}).values_list("pk", flat=True)

    @classmethod
    def filter_attr_date(cls, attr, date, date2=None, mode="exact", **kwargs):
        fmt = "%Y/%m/%d"
        date = datetime.datetime.strptime(date, fmt)
        date2 = datetime.datetime.strptime(date2, fmt) if date2 else None
        if mode == "exact":
            mode = "range"
            date2 = date
        if mode == "range":
            date = datetime.datetime.combine(date, datetime.time.min)
            date2 = datetime.datetime.combine(date2, datetime.time.max)

        return cls.filter_attr_num(attr, date, date2, mode, **kwargs)

    @classmethod
    def filter(cls, req, name):
        params = json.loads(req.GET.get("params", "{}"))
        ids = set(cls.get_filters()[name]["filter"](**params))
        arr = [id in ids for id in cls.get_ids()]
        arr.extend([False for x in range(4 - (len(arr) % 4))])
        arr.reverse()
        ba = bitarray(arr)

        return JsonResponse({
            "bfp": f"0x{ba2hex(ba)}"
        })


def model_autocomplete(req):
    m = req.GET["model"]
    query = req.GET["q"]
    app, model_name = m.split(".")
    app = apps.get_app_config(app)
    model = app.get_model(model_name)
    fields = []
    for field in model._meta.fields:
        if isinstance(field, models.CharField):
            fields.append(field.attname)

    q = models.Q()
    for qp in re.split(r"\s+", query):
        oq = models.Q()
        for field in fields:
            oq |= models.Q(**{f"{field}__icontains": qp})
        intval = None
        try:
            intval = int(qp)
        except ValueError:
            pass
        oq |= models.Q(pk=intval)
        q &= oq
    res = []
    for obj in model.objects.filter(q).select_related():
        res.append(obj.as_json())
    return JsonResponse({
        "results": res,
    })
