from django.core.management.base import BaseCommand
from ontology import utils_service


class Command(BaseCommand):

    help = "Create cache for ontologies"

    def handle(self, *args, **options):
        utils_service.cache_ols()
