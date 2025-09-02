from urllib.parse import urlencode
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.conf import settings
from screenx import utils_user_data as user_data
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

weird_names = [
    "../../../../../etc/passwd",
    "/test/name",
    ''.join(chr(i) for i in range(0, 32)),
    ''.join(chr(i) for i in range(32, 64)),
    ''.join(chr(i) for i in range(64, 96)),
    ''.join(chr(i) for i in range(96, 128)),
    "a+b", "a b", "a/b", "a_b", "a%2Fb", "a%2Bb", "a%252Fb", "a%20b", "b"
]

class UserDataViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )
        self.client.login(username='testuser', password='testpassword')

        with self.settings(MEDIA_ROOT=tempfile.gettempdir()):
            # Create user data directory in old format
            self.user_data_dir = os.path.join(tempfile.gettempdir(), 'user_data', str(self.user.pk), 'test')
            os.makedirs(self.user_data_dir, exist_ok=True)

            # Create a test data file
            self.test_data = {'key': 'value'}
            self.test_file_path = os.path.join(self.user_data_dir, 'test_data.json')
            with open(self.test_file_path, 'w') as f:
                json.dump(self.test_data, f)

            # In newer (name encoded format)
            self.test_file2_path = user_data.targetpath(self.user, 'test', 'test_data2') + ".json"
            with open(self.test_file2_path, 'w') as f:
                json.dump(self.test_data, f)

    def tearDown(self):
        # Clean up user data directory
        if os.path.exists(os.path.dirname(self.user_data_dir)):
            shutil.rmtree(os.path.dirname(self.user_data_dir))

    def test_get_user_data(self):
        """Test getting user data"""
        for name in ['test_data', 'test_data2']:
            with self.subTest("", name=name):
                with self.settings(MEDIA_ROOT=tempfile.gettempdir()):
                    data = self.load_data('test', name)
                    self.assertEqual(data, self.test_data)

    def load_data(self, dtype, name):
        response = self.client.get(
            reverse('userdata'),
            {'type': dtype, 'name': name}
        )
        self.assertEqual(response.status_code, 200, f"Response: {response.content}")
        data = json.loads(response.content)
        return data['data']


    def save_data(self, dtype, name, new_data):
        response = self.client.post(
            reverse('userdata'),
            {
                'type': dtype,
                'name': name,
                'data': json.dumps(new_data)
            }
        )
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['status'])

    def list_items(self, dtype):
        response = self.client.get(reverse('userdata'), { 'type': dtype })
        self.assertEqual(response.status_code, 200)
        return json.loads(response.content)["items"]

    def test_save_user_data(self):
        """Test saving user data"""
        new_data = {'new_key': 'new_value'}
        with self.settings(MEDIA_ROOT=tempfile.gettempdir()):
            self.save_data('test', 'new_data', new_data)

            # Verify the data was saved
            new_file_path = os.path.join(self.user_data_dir, 'ud:new_data.json')
            self.assertTrue(os.path.exists(new_file_path))
            with open(new_file_path, 'r') as f:
                saved_data = json.load(f)
                self.assertEqual(saved_data, new_data)

    def test_save_get_weird_names(self):
        for k in weird_names:
            with self.subTest('', k=k):
                with self.settings(MEDIA_ROOT=tempfile.gettempdir()):
                    self.save_data('test', k, { "key": k })
                    items = self.list_items('test')
                    self.assertIn('test_data', items)
                    self.assertIn(k, items)

                    data = self.load_data('test', k)
                    self.assertEqual(data, { "key": k })

                    del_resp = self.client.delete(reverse('userdata'), QUERY_STRING=urlencode({'type': 'test', 'name': k}))
                    self.assertEqual(del_resp.status_code, 200, f"Response: {del_resp.content}")

                    load_resp = self.client.get(reverse('userdata'), {'type': 'test', 'name': k})
                    self.assertEqual(load_resp.status_code, 400)

                    items = self.list_items('test')
                    self.assertNotIn(k, items)

    def test_save_not_conflict(self):
        with self.settings(MEDIA_ROOT=tempfile.gettempdir()):
            for k in weird_names:
                self.save_data('test', k, {"case": k})
            items = self.list_items('test')
            for k in weird_names:
                self.assertIn(k, items)
                data = self.load_data('test', k)
                self.assertEqual(data, {"case": k})

class BigRequestViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )
        self.client.login(username='testuser', password='testpassword')
        self.user_data_dir = os.path.join(tempfile.gettempdir(), 'user_data', str(self.user.pk), 'test')
        os.makedirs(self.user_data_dir, exist_ok=True)
        self.test_data = {'key': 'value'}

    def tearDown(self):
        if os.path.exists(self.user_data_dir):
            shutil.rmtree(self.user_data_dir)

    def init_big_request(self, dtype, name):
        response = self.client.get(
            reverse('bigrequest'),
            {'type': dtype, 'name': name, 'init': 1}
        )
        self.assertEqual(response.status_code, 200)
        return json.loads(response.content)['dir']

    def save_big_request_data(self, tmpdir, key, data):
        response = self.client.post(
            reverse('bigrequest'),
            json.dumps({
                'dir': tmpdir,
                'key': key,
                'data': data
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.content)
        self.assertTrue(result['status'])

    def finish_big_request(self, tmpdir, dtype, name):
        response = self.client.post(
            reverse('bigrequest'),
            json.dumps({
                'dir': tmpdir,
                'type': dtype,
                'name': name,
                'finish': 1
            }),
            content_type='application/json'
        )
        self.assertEqual(response.status_code, 200)
        result = json.loads(response.content)
        self.assertTrue(result['status'])

    def load_big_request_data(self, dtype, name, key):
        response = self.client.get(
            reverse('bigrequest'),
            {'type': dtype, 'name': name, 'key': key}
        )
        self.assertEqual(response.status_code, 200, f"Response: {response}")
        return json.loads(response.content)['data']

    def list_big_request_keys(self, dtype, name):
        response = self.client.get(
            reverse('bigrequest'),
            {'type': dtype, 'name': name}
        )
        self.assertEqual(response.status_code, 200)
        return list(json.loads(response.content)['keys'].keys())

    def test_save_and_load(self):
        with self.settings(MEDIA_ROOT=tempfile.gettempdir()):
            tmpdir = self.init_big_request('test', 'test_data')
            self.assertTrue(os.path.exists(user_data.tmpdir(self.user, tmpdir)))
            for key in weird_names:
                self.save_big_request_data(tmpdir, key, {'test': key})
            self.finish_big_request(tmpdir, 'test', 'test_data')

            keys = self.list_big_request_keys('test', 'test_data')
            for key in weird_names:
                self.assertIn(key, keys)

            for key in weird_names:
                data = self.load_big_request_data('test', 'test_data', key)
                self.assertEqual(data, {'test': key})


    def test_weird_names(self):
        with self.settings(MEDIA_ROOT=tempfile.gettempdir()):
            for name in weird_names:
                with self.subTest(name=name):
                    tmpdir = self.init_big_request('test', name)
                    self.save_big_request_data(tmpdir, 'data_key', {'name': name})
                    self.finish_big_request(tmpdir, 'test', name)

                    keys = self.list_big_request_keys('test', name)
                    self.assertIn('data_key', keys)

                    data = self.load_big_request_data('test', name, 'data_key')
                    self.assertEqual(data, {'name': name})

    def test_tmpdir_delete(self):
        with self.settings(MEDIA_ROOT=tempfile.gettempdir()):
            tmpdir = self.init_big_request('test', 'test_data')
            self.save_big_request_data(tmpdir, 'key1', {'test': 'data1'})

            response = self.client.delete(
                reverse('bigrequest'),
                json.dumps({'dir': tmpdir}),
                content_type='application/json'
            )
            self.assertEqual(response.status_code, 200)
            result = json.loads(response.content)
            self.assertTrue(result['status'])

            self.assertFalse(os.path.exists(user_data.tmpdir(self.user, tmpdir)))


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
