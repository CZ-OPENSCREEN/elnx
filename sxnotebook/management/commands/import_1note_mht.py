import os
import re
from bs4 import BeautifulSoup, element
import locale
import datetime
import pytz

from django.core.management.base import BaseCommand
from django.db import transaction
# from lxml import html

# from sxnotebook.utils_db import importMHTML
# from sxnotebook.utils import MHTMLParser
from sxnotebook.utils_db import ImportMHTML
from sxnotebook.models import Record, RecordVersion, Collection
from screenx.models import Project, User


def file_type(f):
    if os.path.exists(f) and os.path.isfile(f):
        return f
    else:
        raise ValueError("Not a file")


class Command(BaseCommand):

    def add_arguments(eslf, parser):
        parser.add_argument("file", type=file_type, help="File to process")
        parser.add_argument(
            "-l", "--locale", dest="locale", default=None,
            help="Which locale to use (mainly for parsing dates"
        )
        parser.add_argument(
            "-d", "--date-format", dest="df", help="Python date formating",
            required=True
        )
        parser.add_argument(
            "-h12", action="store_true", default=False, help="User 12h time format",
            dest="h12"
        )

        parser.add_argument(
            "-t", "--timezone", default=None, help="Which timezone to use to parse dates",
            dest="tz"
        )

        parser.add_argument(
            "-p", "--project-id", help="Project ID to import the records",
            dest="project", type=int, default=None
        )

        parser.add_argument(
            "-c", "--collection", help="Collection name to import the records",
            dest="collection", default=None
        )

        parser.add_argument(
            "-u", "--username", help="User to create record with", dest="user", default=None
        )

    @transaction.atomic
    def handle(self, *args, **options):

        if options["locale"]:
            locale.setlocale(locale.LC_ALL, options["locale"])

        tz = None
        if options["tz"]:
            tz = pytz.timezone(options["tz"])

        def is_tag(name=None):
            return lambda e: (
                isinstance(e, element.Tag) and (e.name == name if name is not None else True)
            )

        def sub(s):
            return re.sub(r"\s+", " ", s)

        def parse_date(d, t):
            date = datetime.datetime.strptime(d, options["df"])
            time = datetime.datetime.strptime(t, f"%H:%M{' %p' if options['h12'] else ''}")
            if not (date and time):
                return None
            res = datetime.datetime.combine(date.date(), time.time())
            if tz:
                res = tz.localize(res)
            return res

        def process_table(t):
            title = date = time = None
            pd = None
            for tr in t.find_all("tr"):
                for td in tr.find_all("td"):
                    ps = td.find_all("p")
                    if len(ps) == 1 and not title:
                        t = sub(ps[0].text.strip())
                        if t:
                            title = t
                        td.contents = ""
                    elif len(ps) == 2 and not date:
                        date = sub(ps[0].text)
                        time = sub(ps[1].text)
                        pd = parse_date(date, time)
                        td.contents = ""
            return title, pd

        project = collection = user = None
        if options["project"]:
            project = Project.objects.get(pk=options["project"])
            if options["collection"]:
                collection = Collection.objects.get(
                    project=project, name__iexact=options["collection"]
                )
            if not options["user"]:
                raise Exception("User is mandatory if project is set")
            user = User.objects.get(username=options["user"])

        with open(options["file"], "rb") as of:
            # res = MHTMLParser(of)
            im = ImportMHTML(of)
            # html = res.parts[0]["body"]
            # soup = BeautifulSoup(html, features="lxml")
            soup = im.soup
            body = soup.find("body")
            # i = 1
            title = None
            for m in [Record, RecordVersion]:
                m._meta.get_field("created").auto_now_add = False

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
                                    tm = ps[1].text
                                    date = parse_date(d, tm)
                                    t.extract()

                            print(f"rec #{i}: {title} {date}")
                            # print(str(ch))
                            if project:
                                res_html, files = im.sub_srcs(ch)
                                rec = Record(
                                    project=project, user=user, collection=collection, created=date
                                )
                                rec.save()
                                rv = RecordVersion(
                                    label=title, text=str(res_html),
                                    created=date, record=rec, user=user
                                )
                                rv.save()
                                rv.files.set(files)
                                # objs.append(rv)
                        except Exception:
                            raise
                    i += 1
            # if objs:
            #     for o in objs:
            #         o.record.save()
            #         o.record = o.record
            #     RecordVersion.objects.bulk_create(objs)
        for m in [Record, RecordVersion]:
            m._meta.get_field("created").auto_now_add = True
