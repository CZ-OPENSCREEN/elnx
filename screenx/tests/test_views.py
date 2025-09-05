import uuid
from django.http import StreamingHttpResponse
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.conf import settings
from django.utils.http import content_disposition_header, parse_header_parameters
from screenx.models import (
    UserGroup, Organization, Attachment, Event, Project,
    ProjectStatus, ProjectType, FinancingModel, Fund, ExternalID,
    UserSetting
)
from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
import json
import os
import tempfile
import shutil

from screenx.file_utils import join_path

User = get_user_model()

class AttachmentViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )
        self.client.login(username='testuser', password='testpassword')

        # Create a temporary file for testing
        self.temp_dir = tempfile.mkdtemp()
        self.temp_file_path = os.path.join(self.temp_dir, 'test_file.txt')
        with open(self.temp_file_path, 'w') as f:
            f.write('Test content')

        # Create an object to attach the file to
        self.content_type = ContentType.objects.get_for_model(User)

        # Create an attachment
        with open(self.temp_file_path, 'rb') as f:
            self.attachment = Attachment.add_attachment(
                self.user,
                of=SimpleUploadedFile('test_file.txt', f.read()),
                attachment_type='test',
                content_type='text/plain'
            )

    def tearDown(self):
        # Clean up temporary files
        shutil.rmtree(self.temp_dir)
        # Clean attachment files
        shutil.rmtree(settings.MEDIA_ROOT)

    def test_get_attachments(self):
        """Test getting attachments for an object"""
        response = self.client.get(
            reverse('attachments'),
            {'model': 'screenx.User', 'pk': self.user.id}
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(len(data['results']), 1)
        self.assertEqual(data['results'][0]['pk'], self.attachment.pk)
        self.assertEqual(data['results'][0]['type'], 'test')
        self.assertEqual(data['results'][0]['filename'], 'test_file.txt', str(data))

    def test_get_attachment_file(self):
        """Test getting an attachment file"""
        response = self.client.get(
            reverse('get-attachment', args=[self.attachment.pk]),
          #  {'model': 'screenx.User', 'pk': self.user.id}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'text/plain')
        self.assertEqual('attachment; filename="test_file.txt"', response['Content-Disposition'])
        if isinstance(response, StreamingHttpResponse): # DEBUG = True
            self.assertEqual(next(iter(response.streaming_content)), b'Test content')
        else:
            self.assertEqual(response["X-Accel-Redirect"], f"/media-secure/{self.attachment.file.name}")

    def test_upload_attachment(self):
        """Test uploading an attachment to an object"""
        # Create a new temporary file for upload
        upload_file_path = join_path(self.temp_dir, 'upload_test.txt')
        with open(upload_file_path, 'w') as f:
            f.write('Upload test content')
        
        with open(upload_file_path, 'rb') as f:
            upload_file = SimpleUploadedFile('upload_test.txt', f.read(), content_type='text/plain')
            
            response = self.client.post(
                reverse('attachments'),
                {
                    'model': 'screenx.User',
                    'pk': self.user.id,
                    'file': upload_file,
                    'type': 'upload_test'
                }
            )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue('created' in data)
        
        # Verify the attachment was created
        attachments = Attachment.get_attachments(self.user)
        self.assertEqual(attachments.count(), 2)  # Original + uploaded
        
        # Check the uploaded attachment
        uploaded_attachment = attachments.filter(type='upload_test').first()
        self.assertIsNotNone(uploaded_attachment)
        self.assertEqual(uploaded_attachment.name, 'upload_test.txt')

    def test_upload_attachment_with_various_filenames(self):
        """Test uploading attachments with various filenames that could cause filesystem issues"""
        test_cases = [
            ('normal.txt', None),
            ('file with spaces.txt', None),
            ('fíleñame.txt', None),
            ('../../etc/passwd', 'passwd'),
            ('/bin/bash', 'bash'),
            ('a' * 240 + '.txt', None),
        ]

        for filename, expected_name in test_cases:
            expected_name = expected_name or filename
            with self.subTest(filename=filename):
                upload_file_path = join_path(self.temp_dir, 'tmp_file.txt')
                with open(upload_file_path, 'w') as f:
                    f.write(f'Content for {filename}')
                id = str(uuid.uuid4())[:25]

                with open(upload_file_path, 'rb') as f:
                    upload_file = SimpleUploadedFile(filename, f.read(), content_type='text/plain')

                    response = self.client.post(
                        reverse('attachments'),
                        { 'model': 'screenx.User',
                          'pk': self.user.id,
                          'file': upload_file,
                          'type': f'test_{id}' })

                self.assertEqual(response.status_code, 200, f"response: {response.content}")
                data = json.loads(response.content)
                self.assertTrue('created' in data)

                # check the uploaded attachment in DB
                attachments = Attachment.get_attachments(self.user)
                uploaded_attachment = attachments.filter(type=f'test_{id}').first()
                self.assertIsNotNone(uploaded_attachment)
                self.assertEqual(uploaded_attachment.name, expected_name)

                # check the attachment can be downloaded
                response = self.client.get(
                    reverse('get-attachment', args=[uploaded_attachment.pk])
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(parse_header_parameters(response["Content-Disposition"])[1]["filename"], expected_name)

                if uploaded_attachment:
                    uploaded_attachment.delete()

    def test_rename_attachment(self):
        """Test renaming an attachment"""
        response = self.client.patch(
            reverse('attachments'),
            json.dumps({
                'attachment': self.attachment.pk,
                'filename': '../nasty/new name.txt'
            }),
            content_type='application/json'
        )

        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue('modified' in data)
        self.assertEqual(data['modified']['filename'], 'new name.txt')

        self.attachment.refresh_from_db()
        self.assertEqual(self.attachment.name, 'new name.txt')
        self.assertIn("new+name.txt", self.attachment.file.name)


class UserDataViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )
        self.client.login(username='testuser', password='testpassword')

        # Create user data directory
        self.user_data_dir = os.path.join(tempfile.gettempdir(), 'user_data', str(self.user.pk), 'test')
        os.makedirs(self.user_data_dir, exist_ok=True)

        # Create a test data file
        self.test_data = {'key': 'value'}
        self.test_file_path = os.path.join(self.user_data_dir, 'test_data.json')
        with open(self.test_file_path, 'w') as f:
            json.dump(self.test_data, f)

    def tearDown(self):
        # Clean up user data directory
        if os.path.exists(os.path.dirname(self.user_data_dir)):
            shutil.rmtree(os.path.dirname(self.user_data_dir))

    def test_get_user_data(self):
        """Test getting user data"""
        with self.settings(MEDIA_ROOT=tempfile.gettempdir()):
            response = self.client.get(
                reverse('userdata'),
                {'type': 'test', 'name': 'test_data'}
            )
            self.assertEqual(response.status_code, 200)
            data = json.loads(response.content)
            self.assertEqual(data['data'], self.test_data)

    def test_save_user_data(self):
        """Test saving user data"""
        new_data = {'new_key': 'new_value'}
        with self.settings(MEDIA_ROOT=tempfile.gettempdir()):
            response = self.client.post(
                reverse('userdata'),
                {
                    'type': 'test',
                    'name': 'new_data',
                    'data': json.dumps(new_data)
                }
            )
            self.assertEqual(response.status_code, 200)
            data = json.loads(response.content)
            self.assertTrue(data['status'])

            # Verify the data was saved
            new_file_path = os.path.join(self.user_data_dir, 'new_data.json')
            self.assertTrue(os.path.exists(new_file_path))
            with open(new_file_path, 'r') as f:
                saved_data = json.load(f)
                self.assertEqual(saved_data, new_data)


class TagsViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )
        self.client.login(username='testuser', password='testpassword')

        # Add tags to the user
        self.user.tags.add('tag1', 'tag2', 'tag3')

    def test_get_tags(self):
        """Test getting tags for an object"""
        response = self.client.get(
            reverse('tags'),
            {'model': 'screenx.User', 'pk': self.user.id}
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(set(data['tags']), {'tag1', 'tag2', 'tag3'})

    def test_add_tag(self):
        """Test adding a tag to an object"""
        response = self.client.patch(
            reverse('tags'),
            json.dumps({
                'model': 'screenx.User',
                'pk': self.user.id,
                'tag': 'tag4'
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['status'])

        # Verify the tag was added
        self.user.refresh_from_db()
        self.assertTrue('tag4' in self.user.tags.names())

    def test_remove_tag(self):
        """Test removing a tag from an object"""
        response = self.client.delete(
            reverse('tags'),
            json.dumps({
                'model': 'screenx.User',
                'pk': self.user.id,
                'tag': 'tag1'
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['status'])

        # Verify the tag was removed
        self.user.refresh_from_db()
        self.assertFalse('tag1' in self.user.tags.names())


class SettingsViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )
        self.client.login(username='testuser', password='testpassword')

        # Create a user setting
        self.user_setting = UserSetting.objects.create(
            user=self.user,
            key='test_key',
            settings={'test_setting': 'test_value'}
        )

    def test_get_settings(self):
        """Test getting user settings"""
        response = self.client.get(
            reverse('settings'),
            {'key': 'test_key'}
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertEqual(data, {'test_setting': 'test_value'})

    def test_save_settings(self):
        """Test saving user settings"""
        new_settings = {'new_setting': 'new_value'}
        response = self.client.post(
            reverse('settings'),
            {
                'key': 'new_key',
                'settings': json.dumps(new_settings)
            }
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['status'])

        # Verify the settings were saved
        setting = UserSetting.objects.get(user=self.user, key='new_key')
        self.assertEqual(setting.settings, new_settings)

    def test_update_settings(self):
        """Test updating user settings"""
        updated_settings = {'updated_setting': 'updated_value'}
        response = self.client.post(
            reverse('settings'),
            {
                'key': 'test_key',
                'settings': json.dumps(updated_settings)
            }
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['status'])

        # Verify the settings were updated
        self.user_setting.refresh_from_db()
        self.assertEqual(self.user_setting.settings, updated_settings)
