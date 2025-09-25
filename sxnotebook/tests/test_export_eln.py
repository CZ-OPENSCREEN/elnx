import zipfile
import uuid
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.contrib.auth import get_user_model
from screenx.models import (
    Project, User
)
from sxnotebook.models import (
    Collection, Record, RecordVersion, RecordFile
)
from sxnotebook.export import ELNFormatExport
from sxnotebook import utils_db as dbutils

User = get_user_model()

class MetadataFileFormatTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username = 'user',
            password = 'pswd'
        )

        self.project = Project.objects.create(
            name = 'Test Project',
        )

        self.collection = Collection.objects.create(
            name = "Test Collection",
            slug = "test-collection",
            project = self.project,          
        ) 

        self.record = Record.objects.create(
            user = self.user,
            project = self.project,
            collection = self.collection,            
        )

        self.record_file = RecordFile.objects.create(
            id = str(uuid.uuid4()),
            file=SimpleUploadedFile("test.txt", b"file content", content_type="text/plain"),
            name = "Test Record File",
            type = "txt",
            md5hash = "dummy"
        )

        self.record_version = RecordVersion.objects.create(
            record = self.record,
            label = "Test Record",
            user = self.user,
        )
        self.record_version.files.set([self.record_file]) 

        self.exporter = ELNFormatExport(
            ids = [self.project.id],
            project_url = "/dummy/"
        )

    def _run_export(self):
        zip_bytes_io = self.exporter.run()
        zip_bytes_io.seek(0)
        return zip_bytes_io

    def test_export_contents(self):
        zip_bytes_io = self._run_export()
        with zipfile.ZipFile(zip_bytes_io, 'r') as zip_file:
            files = zip_file.namelist()
            print(f"Files created: {files}")

    def test_metadata_present(self):
        zip_bytes_io = self._run_export()
        with zipfile.ZipFile(zip_bytes_io, 'r') as zip_file:
            files = zip_file.namelist()
            metadata_files = [f for f in files if f.endswith('ro-crate-metadata.json')]
            self.assertTrue(metadata_files, "ro-crate-metadata.json not found in the archive")

    def test_metadata_content(self):
        zip_bytes_io = self._run_export()
        with zipfile.ZipFile(zip_bytes_io, 'r') as zip_file:
            files = zip_file.namelist()
            
            metadata_file = None
            for f in files:
                if f.endswith('ro-crate-metadata.json'):
                    metadata_file = f
                    break
            
            if metadata_file:
                content = zip_file.read(metadata_file).decode('utf-8')
                print(content)
            else:
                self.fail("ro-crate-metadata.json not found in the archive")

