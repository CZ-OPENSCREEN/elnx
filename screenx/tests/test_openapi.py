import json
from screenx.models import User
from django.test import TestCase, Client
from django.conf import settings


class ApiViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            is_superuser=True,
            is_staff=True
        )
        self.client.force_login(self.admin_user)

    def test_returned_schema_yaml(self):
        response = self.client.get("/api/schema/", headers={"Accept": "application/yaml"})
        assert response.status_code == 200
        import yaml
        data = yaml.safe_load(response.content)
        assert "components" in data
        assert "paths" in data
        assert data["openapi"].startswith("3.")

    def test_returned_schema(self):
        response = self.client.get("/api/schema/", headers={"Accept": "application/json"})
        assert response.status_code == 200
        data = json.loads(response.content)
        assert "components" in data
        assert "paths" in data
        assert data["openapi"].startswith("3.")
