import os
import shutil

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from screenx.utils.file import join_path
from screenx.utils import ImportFiles


class Command(BaseCommand):
    help = (
        "Move finished import directories from the old flat layout "
        "MEDIA_ROOT/import/finished/TIMESTAMP_USERNAME_TYPE into "
        "MEDIA_ROOT/import/finished/YEAR/MONTH/. "
        "Year and month are taken from the timestamp in the directory name, "
        "never from mtime, so the result is always the same as what "
        "ImportFiles.finished_dir() creates. "
        "Filesystem only, no database changes. Safe to run repeatedly "
        "(already sorted directories are skipped), use --reverse to undo. "
        "Run once per instance after deploying the new layout, e.g. "
        "./manage.py reorganize_finished_imports --root /mnt/data/screenx/media"
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--root", default=None,
            help="MEDIA_ROOT to reorganize (default: settings.MEDIA_ROOT)"
        )
        parser.add_argument(
            "--dry-run", action="store_true", default=False,
            help="Only print what would be done, don't move anything"
        )
        parser.add_argument(
            "--reverse", action="store_true", default=False,
            help="Move the directories back to the old flat layout"
        )

    def collect(self, root: str, reverse: bool):
        """
        Returns (moves, in_place, collisions, leftovers) where moves is a list
        of (source, destination) pairs of finished import directories
        """
        finished = join_path(root, "import", "finished")
        moves = []
        in_place = 0
        collisions = []

        for src in ImportFiles.iter_finished_dirs(root):
            name = os.path.basename(src)
            if reverse:
                dst_parent = finished
            else:
                ts = ImportFiles.FINISHED_DIR_RE.match(name).group(1)
                # YEAR/MONTH of the import itself
                dst_parent = join_path(finished, ts[:4], ts[4:6])
            if os.path.abspath(os.path.dirname(src)) == os.path.abspath(dst_parent):
                in_place += 1
                continue
            dst = join_path(dst_parent, name)
            if os.path.exists(dst):
                collisions.append((src, dst))
            else:
                moves.append((src, dst))

        leftovers = [
            d for d in sorted(os.listdir(finished))
            if not ImportFiles.FINISHED_DIR_RE.match(d)
            and not (d.isdigit() and os.path.isdir(join_path(finished, d)))
        ]
        return moves, in_place, collisions, leftovers

    def prune_empty(self, root: str):
        """Remove empty YEAR/MONTH directories left behind by --reverse"""
        finished = join_path(root, "import", "finished")
        for year in sorted(os.listdir(finished)):
            ydir = join_path(finished, year)
            if not (year.isdigit() and os.path.isdir(ydir)):
                continue
            for month in sorted(os.listdir(ydir)):
                mdir = join_path(ydir, month)
                if os.path.isdir(mdir) and not os.listdir(mdir):
                    os.rmdir(mdir)
            if not os.listdir(ydir):
                os.rmdir(ydir)

    def handle(self, *args, **options):
        root = options["root"] or settings.MEDIA_ROOT
        finished = join_path(root, "import", "finished")
        if not os.path.isdir(finished):
            raise CommandError(f"No import directory found: {finished}")

        dry_run = options["dry_run"]
        reverse = options["reverse"]
        moves, in_place, collisions, leftovers = self.collect(root, reverse)
        layout = "flat" if reverse else "YEAR/MONTH"
        prefix = "[dry-run] " if dry_run else ""

        for src, dst in moves:
            self.stdout.write(
                f"{prefix}{os.path.relpath(src, finished)} "
                f"-> {os.path.relpath(dst, finished)}"
            )
        if not dry_run:
            for src, dst in moves:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                # same filesystem in practice, shutil.move falls back to copy
                shutil.move(src, dst)
            if reverse:
                self.prune_empty(root)
        self.stdout.write(
            f"{prefix}Moved {len(moves)} finished import director(ies) to the "
            f"{layout} layout, {in_place} already in place."
        )

        for src, dst in collisions:
            self.stderr.write(f"NOT moved, {dst} already exists (source: {src})")
        if collisions:
            self.stderr.write(
                f"{len(collisions)} director(ies) could not be moved because a "
                "directory of the same name already exists in the target month."
            )
        if leftovers:
            self.stderr.write(
                f"{len(leftovers)} entit(ies) in {finished} do not look like a "
                "finished import directory and were left untouched: "
                + ", ".join(leftovers[:20])
                + (" ..." if len(leftovers) > 20 else "")
            )
