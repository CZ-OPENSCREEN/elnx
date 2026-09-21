import os
import re
from bs4 import element
import locale
import datetime
import pytz
import sys
import io
import json
import zipfile

from django.core.management.base import BaseCommand
from django.db import transaction
# from django.utils.timezone import now
from django.utils.text import slugify
# from lxml import html

# from sxnotebook.utils_db import importMHTML
# from sxnotebook.utils import MHTMLParser
from screenx.file_utils import join_path
from sxnotebook.utils_db import ImportMHTML
# from sxnotebook.models import Record, RecordVersion, Collection
from sxnotebook.export import checkdir
# from screenx.models import Project, User


def file_type(f):
    if os.path.exists(f) and os.path.isfile(f):
        return f
    else:
        raise ValueError("Not a file")


date_formats = {
    "en-AU": {
        "locale": "en_GB.utf8",
        "date": "%A, %d %B %Y",
        "time": True
    },
    "cs-CZ": {
        "locale": "cs_CZ.utf8",
        "date": "%A %d. %B %Y",
        "time": False,
    },
    "en-US": {
        "locale": "en_GB.utf8",
        "date": "%A, %B %d, %Y",
        "time": True
    }

}


class Command(BaseCommand):

    def add_arguments(self, parser):
        parser.add_argument("file", type=file_type, help="File to process")
        # parser.add_argument(
        #     "-l", "--locale", dest="locale", default=None, nargs="+",
        #     help="Which locale to use (mainly for parsing dates"
        # )
        # parser.add_argument(
        #     "-d", "--date-format", dest="df", help="Python date formatting",
        #     required=True, nargs="+"
        # )
        # parser.add_argument(
        #     "-tf", "--time-format", default=24, nargs="+",
        #     help="User 12h time format", dest="tf", choices=[12, 24],
        #     type=int
        # )

        parser.add_argument(
            "-t", "--timezone", default="Europe/Prague",
            help="Which timezone to use to parse dates",
            dest="tz"
        )

        # parser.add_argument(
        #     "-p", "--project-id", help="Project ID to import the records",
        #     dest="project", type=int, default=None
        # )

        # parser.add_argument(
        #     "-c", "--collection", help="Collection name to import the records",
        #     dest="collection", default=None
        # )

        # parser.add_argument(
        #     "-C", "--collection-id", help="Collection ID to import the records",
        #     dest="collection_id", default=None
        # )

        parser.add_argument(
            "-u", "--username", help="User to create record with", dest="user", default=None
        )

        parser.add_argument(
            "-o", "--output", help="Output file name", dest="output", default=None
        )

    def parse_time(self, t, loc):
        try:
            return datetime.datetime.strptime(
                t, f"%H:%M{' %p' if loc['time'] else ''}"
            )
        except ValueError:
            return datetime.datetime.strptime(
                t, f"%H:%M{' %p' if not loc['time'] else ''}"
            )

    def parse_date(self, d, t, loc=None):
        res = None
        langs = [
            date_formats[loc]
        ] if loc and loc in date_formats else list(date_formats.values())

        for lang in langs:
            try:
                locale.setlocale(locale.LC_ALL, lang["locale"])
                date = datetime.datetime.strptime(d, lang["date"])
                # time = datetime.datetime.strptime(
                #     t, f"%H:%M{' %p' if lang['time'] else ''}"
                # )
                time = self.parse_time(t, lang)
                if date and time:
                    res = datetime.datetime.combine(date.date(), time.time())
                    if self.tz:
                        res = self.tz.localize(res)
                    return res
            except ValueError:
                pass
        # raise Exception(f"Date not parsed: {d} {t} {loc}")
        if res is None and loc is not None:
            return self.parse_date(d, t)
        return res

    @transaction.atomic
    def handle(self, *args, **options):
        # if options["locale"]:
        #     locale.setlocale(locale.LC_ALL, options["locale"])
        # if not (len(options["locale"]) == len(options["tf"]) == len(options["df"])):
        #     raise Exception(
        #         "Argument count if 'locale', 'date-format' and 'time format' should match"
        #     )
        #     return

        # self.date_parse = []
        # for loc, d, t in zip(*[options[o] for o in ["locale", "df", "tf"]]):
        #     self.date_parse.append((loc, d, t))

        # nowTime = now()
        self.tz = None
        if options["tz"]:
            self.tz = pytz.timezone(options["tz"])

        def is_tag(name=None):
            return lambda e: (
                isinstance(e, element.Tag) and (e.name == name if name is not None else True)
            )

        def sub(s):
            return re.sub(r"\s+", " ", s)

        def process_table(t):
            title = pd = None
            # pd = None
            for tr in t.find_all("tr"):
                for td in tr.find_all("td"):
                    ps = td.find_all("p")
                    if len(ps) == 1 and not title:
                        t = sub(ps[0].text.strip())
                        if t:
                            title = t
                        td.contents = ""
                    elif len(ps) == 2 and not pd:
                        lang = ps[0].attrs.get("lang")
                        d = sub(ps[0].text)
                        t = sub(ps[1].text)
                        pd = self.parse_date(d, t, lang)
                        if pd:
                            td.contents = ""
            return title, pd

        # project = collection = user = None
        # if options["project"]:
        #     project = Project.objects_all.get(pk=options["project"])
        #     if options["collection_id"]:
        #         collection = Collection.objects.get(
        #             project=project, pk=options["collection_id"]
        #         )
        #     elif options["collection"]:
        #         collection = Collection.objects.get(
        #             project=project, name__iexact=options["collection"]
        #         )

        #     if not options["user"]:
        #         raise Exception("User is mandatory if project is set")
        #     user = User.objects.get(username=options["user"])

        # if options["user"]:
        #     user = User.objects.get(username=options["user"])

        zip_io = io.BytesIO()
        with (
            open(options["file"], "rb") as of,
            zipfile.ZipFile(zip_io, mode='w', compression=zipfile.ZIP_DEFLATED) as za
        ):
            fn = os.path.splitext(os.path.split(options["file"])[-1])[0]
            # res = MHTMLParser(of)
            im = ImportMHTML(of)
            # html = res.parts[0]["body"]
            # soup = BeautifulSoup(html, features="lxml")
            soup = im.soup
            body = soup.find("body")
            # i = 1
            title = None
            # for m in [Record, RecordVersion]:
            #     m._meta.get_field("created").auto_now_add = False

            # objs = []

            i = 1
            for idx, ch in enumerate(body.children):
                if is_tag("div")(ch):
                    if ch.div:
                        tag_children = list(filter(is_tag(), ch.div.children))
                        try:
                            if tag_children[0].name == "table":
                                title, date = process_table(ch.div.table)
                            else:
                                fch = tag_children[0]
                                if fch.p:
                                    title = sub(fch.p.text)
                                elif fch.img:
                                    title = fch.img.attrs["alt"]
                                    title = re.sub(
                                        "^ink drawings", "", title, flags=re.IGNORECASE
                                    ).strip()
                                fch.extract()
                                t = tag_children[1]
                                if t.name == "table":
                                    _, date = process_table(t)
                                else:
                                    ps = list(filter(is_tag("p"), t.children))
                                    d = sub(ps[0].text)
                                    if len(ps) == 2:
                                        tm = ps[1].text
                                    else:
                                        print(
                                            "WARNING!! - time missing", file=sys.stderr, flush=True
                                        )
                                        tm = "12:00"
                                    lang = ps[0].attrs.get("lang")
                                    date = self.parse_date(d, tm, lang)
                                    t.extract()
                            print(f"rec #{i}: {title} {date}", file=sys.stderr, flush=True)
                            if not date:
                                raise Exception("Date not parsed")
                            # print(str(ch))
                            res_html, files = im.sub_srcs(ch, direct_upload=False)
                            # print(files)
                            rec_path = checkdir(za, join_path(slugify(fn), title)) # TODO: co, nemělo to být slugify(title)?
                            rec_files = []
                            for f in files:
                                fp = checkdir(za, join_path(rec_path, "files", f["name"]))
                                rec_files.append({
                                    "name": os.path.split(fp)[-1],
                                    "type": f["type"],
                                })
                                f["file"].seek(0)
                                za.writestr(fp, f["file"].read())
                                for tnt, tn in f["thumbnails"].items():
                                    fname, _ = os.path.splitext(fp)
                                    tn.seek(0)
                                    za.writestr(f"{fname}_{tnt}.jpg", tn.read())

                            res_rec = {
                                "tags": [],
                                "label": title,
                                "text": str(res_html),
                                "created": date.isoformat(),
                                # "user": {
                                #     "username": options.get("user")
                                # },
                                "files": rec_files,
                            },
                            if options["user"]:
                                res_rec["user"] = {"username": options["user"]}
                            za.writestr(
                                join_path(rec_path, "record.json"),
                                json.dumps(res_rec, indent=2)
                            )
                            # if project:
                            #     rec = Record(
                            #         project=project, user=user, collection=collection,
                            #         created=date, imported=nowTime,
                            #     )
                            #     rec.save()
                            #     rv = RecordVersion(
                            #         label=title, text=str(res_html),
                            #         created=date, record=rec, user=user
                            #     )
                            #     rv.save()
                            #     rv.files.set(files)
                            #     objs.append(rv)
                        except Exception:
                            raise
                    i += 1
            # if objs:
            #     for o in objs:
            #         o.record.save()
            #         o.record = o.record
            #     RecordVersion.objects.bulk_create(objs)
        if options["output"]:
            with open(options["output"], "wb") as w:
                w.write(zip_io.getvalue())
        else:
            print(zip_io.getvalue())
        # for m in [Record, RecordVersion]:
        #     m._meta.get_field("created").auto_now_add = True
