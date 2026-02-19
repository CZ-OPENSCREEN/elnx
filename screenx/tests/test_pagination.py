from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient
from screenx.models import Project, ProjectRole
from rest_framework.exceptions import ParseError

User = get_user_model()


class PaginationTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            is_superuser=True
        )
        self.client.force_authenticate(user=self.user)
        self.project_ids = set()

        for i in range(120):
            project = Project.objects.create(
                name=f'Project {i}',
                short_name=f'proj{i}',
                access='public'
            )
            ProjectRole.objects.create(
                user=self.user,
                project=project,
                role='owner'
            )
            self.project_ids.add(project.id)

    def test_cursor_pagination_basic(self):
        response = self.client.get('/api/projects/')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data['count'], 120)
        self.assertIn('cursor=', data['next'])
        self.assertIsNone(data.get('previous'))
        self.assertEqual(len(data['results']), 100)

    def test_cursor_pagination_navigation(self):
        response = self.client.get('/api/projects/?limit=60')
        data = response.json()
        first_page_ids = {p['pk'] for p in data['results']}

        response = self.client.get(data['next'])
        data = response.json()
        second_page_ids = {p['pk'] for p in data['results']}

        self.assertEqual(len(first_page_ids), 60)
        self.assertEqual(len(second_page_ids), 60)
        self.assertEqual(set(), first_page_ids & second_page_ids)
        self.assertEqual(self.project_ids, first_page_ids | second_page_ids)

    def test_offset_pagination_skip(self):
        response = self.client.get('/api/projects/?limit=60&offset=60')
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(len(data['results']), 60)

        response = self.client.get('/api/projects/?limit=60&offset=0')
        data0 = response.json()

        self.assertEqual(set(), {p['pk'] for p in data['results']} & {p['pk'] for p in data0['results']})
        self.assertEqual(self.project_ids, {p['pk'] for p in data['results']} | {p['pk'] for p in data0['results']})

    def test_offset_pagination_navigation(self):
        response = self.client.get('/api/projects/?limit=60&offset=60')
        data = response.json()
        first_page_ids = {p['pk'] for p in data['results']}
        self.assertIn("cursor=", data['previous'])
        self.assertNotIn("offset=", data['previous'])

        response = self.client.get(data['previous'])
        data = response.json()
        second_page_ids = {p['pk'] for p in data['results']}

        self.assertEqual(len(first_page_ids), 60)
        self.assertEqual(len(second_page_ids), 60)
        self.assertEqual(set(), first_page_ids & second_page_ids)
        self.assertEqual(self.project_ids, first_page_ids | second_page_ids)

        response = self.client.get(data['next'])
        data = response.json()
        self.assertIn("cursor=", data['previous'])
        self.assertNotIn("offset=", data['previous'])
        first_page_again_ids = {p['pk'] for p in data['results']}
        self.assertEqual(first_page_again_ids, first_page_ids)

    def test_offset_pagination_invalid(self):
        response = self.client.get('/api/projects/?limit=10&offset=invalid')
        self.assertEqual(response.status_code, 400)

        response = self.client.get('/api/projects/?limit=10&offset=-1')
        self.assertEqual(response.status_code, 400)
