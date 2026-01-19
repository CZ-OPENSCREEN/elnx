import uuid
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.contrib.auth import get_user_model
from screenx.models import (
    Project, User
)
from sxnotebook.models import (
    Record, RecordVersion, RecordFile
)
from sxnotebook.tasks import publish_to_zenodo_task
from sxnotebook.views import publish_to_zenodo
from screenx.utils_settings import CustomSettings

User = get_user_model()

class ZenodoDepositionTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username = 'srutkova',
            password = 'pswd'
        )

        #self_user_settings = CustomSettings()

        self.project = Project.objects.create(
            name = 'Test Project'
        )

        self.record = Record.objects.create(
            user = self.user,
            project = self.project,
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

    # def test_zenodo_deposition(self):
    #     TODO: 
    #     publish_to_zenodo(self, self.user.id, self.record_version.id)
