import csv
import requests
# import os

from django.conf import settings
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

class Command(BaseCommand):
    help = "Deactivates current LDAP users not found on the LDAP endpoint..."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            default=False,
            help="Dry run of the command (not making changes in the database)",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]

        ldap_lines = [
            line.decode("utf-8") for line in requests.get(
                settings.AUTH_LDAP_ENDPOINT
            ).iter_lines()
        ]

        email2ldap = {line[-1]: line for line in csv.reader(ldap_lines, delimiter=',')}
        User = get_user_model()
        ldap_users = User.objects.filter(ldap=True)

        for user in ldap_users:
            if user.email not in email2ldap:
                if dry_run:
                    print(f"[DR] Deactivating user {user.username}")
                else:
                    user.is_active = False
                    user.save()
