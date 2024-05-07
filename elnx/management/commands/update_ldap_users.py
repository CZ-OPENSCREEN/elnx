import csv
import requests
# import os

from django.conf import settings
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

class Command(BaseCommand):
    help = "Deactivates current LDAP users not found on the LDAP endpoint..."
    missing_args_message = """
        Missing mode argument. 
        Possible values: 
            1) dry - command simulation with no changes in the database
            2) execute - executes the command"""

    def add_arguments(self, parser):
        parser.add_argument(
            "mode",
            type=str,
            default=False,
            help="Mode of the command (dry - not making changes in the database, execute - executes the command)",
        )

    def handle(self, *args, **options):
        mode = options["mode"]
        print(f"{mode.upper()} MODE...")

        ldap_lines = [
            line.decode("utf-8") for line in requests.get(
                settings.AUTH_LDAP_ENDPOINT
            ).iter_lines()
        ]

        username2ldap = {line[0]: line for line in csv.reader(ldap_lines, delimiter=',')}
        User = get_user_model()
        ldap_users = User.objects.filter(ldap=True)

        for user in ldap_users:
            if user.username not in username2ldap:
                print(f"[{mode.upper()}] Deactivating user {user.username}")
                
                if mode == "execute":
                    user.is_active = False
                    user.save()
