from screenx.models import User
from django.test import TestCase, Client
from django.urls import reverse
from django.conf import settings


class AdminViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            is_superuser=True,
            is_staff=True
        )
        self.client.force_login(self.admin_user)

    def test_it_loads_at_least(self):
        response = self.client.get("/admin/")
        assert response.status_code == 200
