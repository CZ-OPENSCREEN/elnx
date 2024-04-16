import csv
import requests
# import os

from django.conf import settings
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

class Command(BaseCommand):

    def handle(self, *args, **options):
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
                user.is_active = False
                user.save()
