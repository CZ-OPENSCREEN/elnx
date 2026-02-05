import os

from django.core.management.base import BaseCommand

from screenx.file_utils import join_path
from sxnotebook.models import RecordFile
from sxnotebook.utils import create_thumbnails


class Command(BaseCommand):

    def add_arguments(self, parser):
        parser.add_argument("--imgid", "-i", dest="imgid")
        parser.add_argument("--recid", "-r", dest="recid")
        parser.add_argument("--overwrite", "-o", dest="overwrite", action="store_true")
        parser.add_argument("--all", "-a", dest="all", action="store_true")

    def handle(self, *args, **options):
        files = []
        ln = 0
        if options["imgid"]:
            files.push(RecordFile.objects.get(id=options["imgid"]))
            ln = 1
        elif options["recid"]:
            files.extend(
                RecordFile.objects.filter(
                    recordversion__record__id=options["recid"]
                ).distinct()
            )
            ln = len(files)
        elif options["all"]:
            files = RecordFile.objects.all()
            ln = files.count()

        for idx, f in enumerate(files):
            print(f"{idx + 1} / {ln}")
            fp = f.file.path
            if options["overwrite"]:
                d, fn = os.path.split(fp)
                for tn in os.listdir(d):
                    if tn.startswith(f"{f.id}_tn_"):
                        os.remove(join_path(d, tn))
            create_thumbnails(f, None)
        # create_thumbnails(RecordFile.objects.get(id=options["imgid"]), None)
