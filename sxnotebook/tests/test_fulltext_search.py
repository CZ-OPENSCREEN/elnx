from django_utils.middleware import set_current_user
from django.test import TestCase
from django.contrib.auth import get_user_model
from screenx.models import Project, ProjectRole
from sxnotebook.models import Collection, Record, RecordVersion
from sxnotebook import utils_db as dbutils

User = get_user_model()


class FullTextSearchTest(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user("user_a")
        self.user_b = User.objects.create_user("user_b")

        self.project_a = Project.objects.create(
            name="Project A", access=Project.AccessChoices.private
        )
        ProjectRole.objects.create(
            user=self.user_a, project=self.project_a, role=ProjectRole.Roles.researcher
        )

        self.project_b = Project.objects.create(
            name="Project B", access=Project.AccessChoices.private
        )
        ProjectRole.objects.create(
            user=self.user_b, project=self.project_b, role=ProjectRole.Roles.researcher
        )

        self.project_pub = Project.objects.create(
            name="Public Project", access=Project.AccessChoices.public
        )

        self.coll_a = Collection.objects.create(
            name="Coll A", slug="coll-a", project=self.project_a
        )
        self.coll_b = Collection.objects.create(
            name="Coll B", slug="coll-b", project=self.project_b
        )
        self.coll_pub = Collection.objects.create(
            name="Coll Pub", slug="coll-pub", project=self.project_pub
        )

    def _make_version(self, project, collection, label, text, user=None):
        user = user or self.user_a
        rec = Record.objects.create(user=user, project=project, collection=collection)
        return RecordVersion.objects.create(record=rec, label=label, user=user, text=text)

    def test_search_project_basic(self):
        rv = self._make_version(
            self.project_a, self.coll_a, "Protein assay", "We studied proteins today"
        )
        set_current_user(self.user_a)
        res = dbutils.search_project(self.project_a, "protein")
        self.assertEqual([r["rec_id"] for r in res], [rv.record_id])

    def test_search_all_isolates_private_projects(self):
        rv_a = self._make_version(
            self.project_a, self.coll_a, "Protein assay", "We studied proteins today"
        )
        rv_b = self._make_version(
            self.project_b, self.coll_b, "Proteomics run", "Protein analysis pipeline",
            user=self.user_b,
        )
        rv_pub = self._make_version(
            self.project_pub, self.coll_pub, "Public proteins", "Proteins are public"
        )

        set_current_user(self.user_a)

        res = dbutils.search_all("protein")["result"]
        rec_ids = {r["rec_id"] for r in res}
        self.assertIn(rv_a.record_id, rec_ids)
        self.assertIn(rv_pub.record_id, rec_ids)
        self.assertNotIn(rv_b.record_id, rec_ids)

        set_current_user(self.user_b)

        res = dbutils.search_all("protein")["result"]
        rec_ids = {r["rec_id"] for r in res}
        self.assertIn(rv_b.record_id, rec_ids)
        self.assertIn(rv_pub.record_id, rec_ids)
        self.assertNotIn(rv_a.record_id, rec_ids)


    def test_search_project_matches(self):
        rv = self._make_version(
            self.project_a, self.coll_a, "Assay", "We studied proteins today"
        )
        res = dbutils.search_project(self.project_a, "protein")
        self.assertEqual([r["rec_id"] for r in res], [rv.record_id])
        res = dbutils.search_project(self.project_a, "today protein")
        self.assertEqual([r["rec_id"] for r in res], [rv.record_id])
        res = dbutils.search_project(self.project_a, '"proteins today" ')
        self.assertEqual([r["rec_id"] for r in res], [rv.record_id])
        res = dbutils.search_project(self.project_a, '"today proteins" ')
        self.assertEqual([r["rec_id"] for r in res], [])

    def test_search_all_matches(self):
        rv = self._make_version(
            self.project_a, self.coll_a, "Protein assay", "We studied proteins today"
        )
        set_current_user(self.user_a)
        res = dbutils.search_all("prote", autocomplete=False)
        self.assertEqual(res["result"], [])

        res = dbutils.search_all("protein", autocomplete=False)
        self.assertEqual([r["rec_id"] for r in res["result"]], [rv.record_id])

        res = dbutils.search_all("prote", autocomplete=True)
        self.assertEqual([r["rec_id"] for r in res["result"]], [rv.record_id])
        self.assertEqual(0, res["expected_result_count"]) # there will be zero when matching by keyword

        # only last word is prefix search
        res = dbutils.search_all("prote ", autocomplete=True)
        self.assertEqual(res["result"], [])
        res = dbutils.search_all("prote today", autocomplete=True)
        self.assertEqual(res["result"], [])
