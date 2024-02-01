from django.core.management.base import BaseCommand

from sxnotebook.models import RecordFile
from sxnotebook.utils import create_thumbnails


class Command(BaseCommand):

    def add_arguments(self, parser):
        parser.add_argument("imgid")

    def handle(self, *args, **options):
        create_thumbnails(RecordFile.objects.get(id=options["imgid"]), None)
