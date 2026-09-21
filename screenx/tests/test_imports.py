from django.conf import settings
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.contenttypes.models import ContentType
import json
from django.contrib.auth.models import Permission
from django.apps import apps
from screenx.models import User


class ImportPermissionsTest(TestCase):
    def setUp(self):
        self.client = Client()

        # Super-user with all permissions
        self.super_user = User.objects.create_user(
            username='almost_super_user',
            email='ImportPermissionsTest@example.com',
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
        )


