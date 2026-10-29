from screenx.models import ProjectStatus
from screenx.models import UserToGroup
import secrets
from screenx.models import UserGroup
from django.core.management import CommandError
from screenx.models import User
from screenx.utils.db import get_cursor
import os
from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.apps import apps
from django import dispatch

on_db_init = dispatch.Signal()

def prod_db_init(group_name: str = "Default group",
                 group_short: str = "default",
                 admin_name: str | None = None,
                 admin_password: str | None = None,
):
    ProjectStatus.objects.bulk_create([
        ProjectStatus(id=1, name="New"),
        ProjectStatus(id=2, name="Accepted"),
        ProjectStatus(id=3, name="Finished"),
        ProjectStatus(id=4, name="Pending"),
        ProjectStatus(id=5, name="Terminated"),
    ], ignore_conflicts=True)

    group = UserGroup.objects.create(
            name=group_name,
            short_name=group_name,
            description="Default group created automatically during instance initialization. "
                        "You can rename the group and create more groups in /admin/screenx/usergroup/.")

    if admin_name is None:
        admin_name = os.environ.get("SX_INIT_ADMIN_USERNAME", "admin")
    if admin_password is None:
        admin_password = os.environ.get("SX_INIT_ADMIN_PASSWORD")

    if admin_password is None:
        admin_password = f"tmppass-{secrets.token_urlsafe(nbytes=12)}"
        print()
        print("+--------------------------------------------------+")
        print(f"|{'CREATING NEW SUPERUSER':^50}|")
        print(f"|{'^^^^^^^^^^^^^^^^^^^^^^':^50}|")
        print("|                                                  |")
        print(f"|{'username:  ' + admin_name:^50}|")
        print(f"|{'password:  ' + admin_password:^50}|")
        print("|                                                  |")
        print("+--------------------------------------------------+")

    user = User.objects.create_superuser(
        username=admin_name,
        email=None,
        password=admin_password)
    UserToGroup.objects.create(user=user, usergroup=group, head=True)

    on_db_init.send(__name__)


class Command(BaseCommand):
    help = "Initialize production database: migrate, create essential objects, create admin user and group"

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear", action="store_true", default=False,
            help="DROP SCHEMA public first. Use for easier repeatable runs"
        )
        parser.add_argument(
            "--if-empty", action="store_true", default=False,
            help="Only perform initialization if database is empty (no users exist)"
        )
        parser.add_argument(
            "--no-migrate", action="store_true", default=False,
            help="Skip migrations"
        )

    def handle(self, *args, clear, no_migrate, if_empty, **options):
        print(options)

        if not no_migrate:
            with get_cursor() as c:
                if clear:
                    self.stdout.write("Clearing existing database")
                    c.execute("drop schema public cascade")
                    c.execute("create schema public")
                c.execute("create extension if not exists unaccent")
                if apps.is_installed("sxcm"):
                    c.execute("create extension if not exists rdkit")
            self.stdout.write("Running migrations...")
            call_command("migrate", "--noinput", verbosity=1)

        if User.objects.exists():
            if if_empty:
                return

            raise CommandError("At least one user already exists, use --clear to delete and re-initialize the database")

        prod_db_init()

        self.stdout.write(self.style.SUCCESS("Database initialized."))
