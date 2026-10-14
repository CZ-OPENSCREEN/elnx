from diff_match_patch import diff_match_patch  # pyrefly: ignore[implicit-reexport]

from django.core.management.base import BaseCommand
from django.db.transaction import atomic

from sxnotebook.models import RecordVersion
from sxnotebook.utils_db import sanitize_html, set_files


class FakeReq:

    def __init__(self, fake_host):
        self.host = fake_host

    def get_host(self):
        return self.host


class Command(BaseCommand):

    def add_arguments(self, parser):
        parser.add_argument("fake_host")

    @atomic
    def handle(self, *args, **options):
        dmp = diff_match_patch()

        freq = FakeReq(options["fake_host"])

        def process(rv, prev_orig=None, prev_mod=None):
            if prev_orig:
                text, _ = dmp.patch_apply(dmp.patch_fromText(rv.text), prev_orig)
            else:
                text = rv.text
            sobj = sanitize_html(freq, text)
            files = list(rv.files.all().values_list("pk", flat=True))
            files.extend([f.id for f in sobj["files"]])
            set_files(rv, files)
            stext = sobj["html"]
            if prev_mod:
                stext_patch = dmp.patch_toText(dmp.patch_make(prev_mod, stext))
            else:
                stext_patch = stext
            rv.text = stext_patch
            rv.save(disable_all_processing=True)
            return text, stext

        for rec in RecordVersion.objects.filter(
            latest=True, text__contains='src="data:image/'
        ).select_related("record"):
            orig, mod = process(rec)
            for rv in RecordVersion.objects.filter(
                record=rec.record, concept=False, latest=False
            ).order_by("-created"):
                orig, mod = process(rv, orig, mod)
