from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.conf import settings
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
            self.attachment = Attachment.objects.create(
                objecttype=self.content_type,
                object_id=self.user.id,
                file=SimpleUploadedFile('test_file.txt', f.read()),
                type='test'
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
        self.assertEqual(data['results'][0]['filename'], 'test_file.txt')

    def test_get_attachment_file(self):
        """Test getting an attachment file"""
        response = self.client.get(
            reverse('get-attachment', args=[self.attachment.pk]),
          #  {'model': 'screenx.User', 'pk': self.user.id}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b'Test content')
        self.assertEqual(response['Content-Type'], 'text/plain')
        self.assertTrue('attachment; filename=test_file.txt' in response['Content-Disposition'])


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
