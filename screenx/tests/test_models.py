from django.test import TestCase
from django.contrib.auth import get_user_model
from screenx.models import (
    UserGroup, Organization, Attachment, Event, Project,
    ProjectStatus, ProjectType, FinancingModel, Fund, ExternalID
)
from django.contrib.contenttypes.models import ContentType
from django.core.files.uploadedfile import SimpleUploadedFile
import os
import tempfile
import shutil

from screenx.file_utils import join_path

User = get_user_model()

class UserModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )

    def test_user_creation(self):
        """Test that a user can be created"""
        self.assertEqual(self.user.username, 'testuser')
        self.assertEqual(self.user.email, 'test@example.com')
        self.assertTrue(self.user.check_password('testpassword'))

    def test_user_fullname(self):
        """Test the fullname property"""
        self.assertEqual(self.user.fullname, 'testuser')

        self.user.first_name = 'Test'
        self.user.last_name = 'User'
        self.user.save()

        self.assertEqual(self.user.fullname, 'Test User')

    def test_user_str(self):
        """Test the string representation of a user"""
        self.assertEqual(str(self.user), 'testuser')

        self.user.first_name = 'Test'
        self.user.last_name = 'User'
        self.user.save()

        self.assertEqual(str(self.user), 'Test User')


class UserGroupModelTest(TestCase):
    def setUp(self):
        self.user_group = UserGroup.objects.create(
            name='Test Group',
            short_name='TG',
            description='A test group'
        )

    def test_user_group_creation(self):
        """Test that a user group can be created"""
        self.assertEqual(self.user_group.name, 'Test Group')
        self.assertEqual(self.user_group.short_name, 'TG')
        self.assertEqual(self.user_group.description, 'A test group')

    def test_user_group_str(self):
        """Test the string representation of a user group"""
        self.assertEqual(str(self.user_group), 'Test Group')

    def test_user_group_settings(self):
        """Test the get_settings method"""
        # Default settings should be empty
        self.assertIsNone(self.user_group.get_settings('test_setting'))

        # Add a setting
        self.user_group.settings = {'settings': {'test_setting': 'test_value'}}
        self.user_group.save()

        # Test getting the setting
        self.assertEqual(self.user_group.get_settings('test_setting'), 'test_value')

        # Test getting multiple settings
        self.user_group.settings = {'settings': {
            'setting1': 'value1',
            'setting2': 'value2'
        }}
        self.user_group.save()

        settings = self.user_group.get_settings('setting1', 'setting2', 'setting3')
        self.assertEqual(settings, ['value1', 'value2', None])


class OrganizationModelTest(TestCase):
    def setUp(self):
        self.organization = Organization.objects.create(
            name='Test Organization'
        )

    def test_organization_creation(self):
        """Test that an organization can be created"""
        self.assertEqual(self.organization.name, 'Test Organization')

    def test_organization_str(self):
        """Test the string representation of an organization"""
        self.assertEqual(str(self.organization), 'Test Organization')


class AttachmentModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )

        # Create a temporary file for testing
        self.temp_dir = tempfile.mkdtemp()
        self.temp_file_path = join_path(self.temp_dir, 'test_file.txt')
        with open(self.temp_file_path, 'w') as f:
            f.write('Test content')

        # Create an object to attach the file to
        self.content_type = ContentType.objects.get_for_model(User)

        # Create an attachment
        with open(self.temp_file_path, 'rb') as f:
            self.attachment = Attachment.add_attachment(
                self.user,
                SimpleUploadedFile('test_file.txt', f.read()),
                attachment_type='test'
            )

    def tearDown(self):
        # Clean up temporary files
        shutil.rmtree(self.temp_dir)

    def test_attachment_creation(self):
        """Test that an attachment can be created"""
        self.assertEqual(self.attachment.objecttype, self.content_type)
        self.assertEqual(self.attachment.object_id, self.user.id)
        self.assertEqual(self.attachment.type, 'test')
        self.assertTrue(self.attachment.file.name.endswith('test_file.txt.bin'), f"Unexpected file name: {self.attachment.file.name}")

    def test_attachment_str(self):
        """Test the string representation of an attachment"""
        self.assertEqual(str(self.attachment), 'test_file.txt')

    def test_get_attachments(self):
        """Test the get_attachments class method"""
        attachments = Attachment.get_attachments(self.user)
        self.assertEqual(attachments.count(), 1)
        self.assertEqual(attachments.first(), self.attachment)


class ProjectModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpassword'
        )

        self.project_status = ProjectStatus.objects.create(
            name='Active',
            description='An active project'
        )

        self.project_type = ProjectType.objects.create(
            name='Research',
            description='A research project',
            prefix='RES'
        )

        self.financing_model = FinancingModel.objects.create(
            name='Grant',
            description='A grant-funded project',
            prefix='GR'
        )

        self.project = Project.objects.create(
            name='Test Project',
            short_name='TP',
            description='A test project',
            status=self.project_status,
            type=self.project_type,
            financing_model=self.financing_model,
            created_by=self.user
        )

    def test_project_creation(self):
        """Test that a project can be created"""
        self.assertEqual(self.project.name, 'Test Project')
        self.assertEqual(self.project.short_name, 'TP')
        self.assertEqual(self.project.description, 'A test project')
        self.assertEqual(self.project.status, self.project_status)
        self.assertEqual(self.project.type, self.project_type)
        self.assertEqual(self.project.financing_model, self.financing_model)
        self.assertEqual(self.project.created_by, self.user)

    def test_project_str(self):
        """Test the string representation of a project"""
        self.assertEqual(str(self.project), f'{self.project.pk}: TP')

        # Test with no short_name
        self.project.short_name = None
        self.project.save()
        self.assertEqual(str(self.project), f'{self.project.pk}: Test Project')
