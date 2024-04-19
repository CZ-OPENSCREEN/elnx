from django.core.management.base import BaseCommand, CommandError
from ontology import utils

class Command(BaseCommand):

    help = "Create cache for ontologies"

    def handle(self, *args, **options):
        for ont in utils.get_ontologies():
            pass
