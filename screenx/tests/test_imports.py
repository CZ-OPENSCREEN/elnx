from django.conf import settings
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
import json
from django.contrib.auth.models import Permission
from django.apps import apps

User = get_user_model()

class ImportPermissionsTest(TestCase):
    def setUp(self):
        self.client = Client()

        # Super-user with all permissions
        self.super_user = User.objects.create_user(
            username='almost_super_user',
            email='ImportPermissionsTest@example.com',
            password='testpassword'
        )
        # Give super user all permissions
        for app_config in apps.get_app_configs():
            for model in app_config.get_models():
                content_type = ContentType.objects.get_for_model(model)
                permissions = Permission.objects.filter(content_type=content_type)
                for permission in permissions:
                    self.super_user.user_permissions.add(permission)

        # User with no permissions
        self.no_perm_user = User.objects.create_user(
            username='no_perm_user',
            email='ImportPermissionsTest2@example.com',
            password='testpassword'
        )

    def test_import_permissions(self):
        """Test import permissions for users without specific import permissions"""
        test_cases = [
            ('endpoints', 'import_readouts', 'sxassay'),
            ('echo', 'change_experiment', 'sxassay'),
            ('activity', 'import_activity', 'sxactivity'),
            ('samplesolids', 'import_samples', 'sxcm'),
            ('samples', 'import_samples', 'sxcm'),
            ('racks', 'import_racks', 'sxcm'),
            ('notebooks', 'import_qc', 'sxqc'), # TODO: the import_notebook permission does not exist, so this will start failing when someone adds it
            ('tickets', 'import_tickets', 'sxhelpdesk'),
            ('qcs', 'import_qc', 'sxqc'),
        ]
        if 'sxcellario' in settings.INSTALLED_APPS:
            test_cases.append(('cellario', 'import_run', 'sxcellario'))

        users = [self.super_user, self.no_perm_user]

        for user in users:
            self.client.login(username=user.username, password='testpassword')
            for import_type, perm_codename, perm_app_label in test_cases:
                with self.subTest(import_type=import_type, user=user.username):
                    if user == self.super_user:
                        perm = Permission.objects.get(codename=perm_codename, content_type__app_label=perm_app_label)
                        user.user_permissions.remove(perm)

                    # Login as the current user

                    # Try to import without the required permission
                    response = self.client.post(
                        reverse('import'),
                        { 'importType': import_type, 'import': '1', 'params': json.dumps({}) }
                    )

                    self.assertEqual(response.status_code, 403, f"Response: {response.content}")

                    if user == self.super_user:
                        perm = Permission.objects.get(codename=perm_codename, content_type__app_label=perm_app_label)
                        user.user_permissions.add(perm)

            self.client.logout()

    def test_import_anonymous(self):
        self.client.logout()
        for import_type in ['echo', 'endpoints']:
            with self.subTest(import_type=import_type):
                response = self.client.post(
                    reverse('import'),
                    { 'importType': import_type, 'import': '1', 'params': json.dumps({}) }
                )

                self.assertEqual(response.status_code, 302)
                self.assertEqual("/login?next=/import", response["Location"])

