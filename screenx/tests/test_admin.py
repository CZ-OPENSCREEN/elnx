from screenx.models import User
from django.test import TestCase, Client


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

    def test_admin_login_redirects(self):
        new_client = Client()
        response = new_client.get("/admin/login/")
        assert response.status_code in {302, 301}
        assert response.headers["Location"] == "/login"

    def test_admin_login_redirects_authenticated(self):
        response = self.client.get("/admin/login/")
        assert response.status_code in {302, 301}
        assert response.headers["Location"] == "/login"

    def test_admin_login_noslash(self):
        response = self.client.get("/admin/login")
        assert response.status_code in {302, 301}
        assert response.headers["Location"].startswith("/admin/login/")
