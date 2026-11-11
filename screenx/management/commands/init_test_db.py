from screenx.utils.db import get_cursor
from screenx.utils.file import join_path
import os
from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.apps import apps


class Command(BaseCommand):
    help = "Initialize test database: migrate, load fixtures, create test user"

    def add_arguments(self, parser):
        parser.add_argument(
            "--clear", action="store_true", default=False,
            help="DROP SCHEMA public first. Use for easier repeatable runs"
        )
        parser.add_argument(
            "--no-migrate", action="store_true", default=False,
            help="Skip migrations"
        )

    def handle(self, *args, clear, no_migrate, **options):
        with get_cursor() as c:
            if clear:
                c.execute("drop schema public cascade")
                c.execute("create schema public")
            c.execute("create extension if not exists rdkit")
            c.execute("create extension if not exists unaccent")
        if not no_migrate:
            self.stdout.write("Running migrations...")
            call_command("migrate", "--noinput", verbosity=1)

        self.stdout.write("Loading init fixtures...")
        self._load_init_fixtures()

        self.stdout.write("Creating test user...")

        self.stdout.write(self.style.SUCCESS("Test database initialized."))

    def _load_fixtures(self, dir):
        for file in os.listdir(dir):
            if not file.endswith((".json", ".jsonl")):
                continue
            file = join_path(dir, file)
            self.stdout.write(f"  Loading {file}")
            try:
                call_command("loaddata", file, verbosity=0)
            except Exception as e:  # noqa: BLE001
                self.stdout.write(self.style.WARNING(f"    Warning: {e}"))


    def _load_init_fixtures(self):
        self._load_fixtures("screenx/fixtures")
        for app_config in apps.get_app_configs():
            init_fixtures_dir = join_path(app_config.path, "fixtures", "init")
            if os.path.isdir(init_fixtures_dir):
                self._load_fixtures(init_fixtures_dir)
        self._load_fixtures("playwright_tests/fixtures")
