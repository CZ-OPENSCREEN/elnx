from django_utils.middleware import set_current_user
from django.utils import timezone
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

    def test_headlines_in_matches(self):
        rv = self._make_version(
            self.project_a, self.coll_a, "Protein assay", "We studied proteins today"
        )
        set_current_user(self.user_a)
        res = dbutils.search_project(self.project_a, "protein")
        matches = res[0]["matches"]
        self.assertIn("Protein", " ".join(matches[0]["highlighted"]))
        self.assertIn("proteins", " ".join(matches[0]["highlighted"]))
        self.assertIn("assay", " ".join(matches[0]["other"]))

    def test_ranking_label_before_body(self):
        rv_body = self._make_version(
            self.project_a, self.coll_a, "Random label", "Protein analysis here"
        )
        rv_label = self._make_version(
            self.project_a, self.coll_a, "Protein structure", "Some other text"
        )
        set_current_user(self.user_a)
        res = dbutils.search_all("protein")["result"]
        rec_ids = [r["rec_id"] for r in res]
        self.assertGreater(res[0]["ranking_score"], res[1]["ranking_score"])
        self.assertEqual(rec_ids[0], rv_label.record_id)
        self.assertIn(rv_body.record_id, rec_ids)

    def test_ranking_closeness(self):
        rv1 = self._make_version(
            self.project_a, self.coll_a, "blabla", "proteins folding bla bla kecy kecy"
        )
        rv2 = self._make_version(
            self.project_a, self.coll_a, "blabla", "proteins bla bla kecy kecy folding"
        )
        set_current_user(self.user_a)
        res = dbutils.search_all("protein folding")["result"]
        rec_ids = [r["rec_id"] for r in res]
        self.assertGreater(res[0]["ranking_score"], res[1]["ranking_score"])
        self.assertEqual(rec_ids[0], rv1.record_id)
        self.assertIn(rv2.record_id, rec_ids)

    def test_search_in_tags(self):
        rv = self._make_version(
            self.project_a, self.coll_a, "bla", "nothing interesting here"
        )
        rv.tag_names = ["protein-tag"]
        rv.save()
        set_current_user(self.user_a)
        res = dbutils.search_project(self.project_a, "protein")
        self.assertIn(rv.record_id, [r["rec_id"] for r in res])

    def test_excludes_concept_and_non_latest(self):
        rec = Record.objects.create(
            user=self.user_a, project=self.project_a, collection=self.coll_a
        )
        RecordVersion.objects.create(
            record=rec, label="Concept protein", user=self.user_a, text="x", concept=True
        )
        RecordVersion.objects.create(
            record=rec, label="Old protein", user=self.user_a, text="x", latest=False
        )
        latest = RecordVersion.objects.create(
            record=rec, label="Latest protein", user=self.user_a, text="x"
        )
        set_current_user(self.user_a)
        rec_ids = [r["rec_id"] for r in dbutils.search_project(self.project_a, "protein")]
        self.assertEqual(rec_ids, [latest.record_id])

    def test_filter_projects_rejects_inaccessible(self):
        self._make_version(
            self.project_b, self.coll_b, "Protein secret", "Secret", user=self.user_b
        )
        set_current_user(self.user_a)
        from django.core.exceptions import PermissionDenied
        with self.assertRaises(PermissionDenied):
            dbutils.search_all("protein", filter_projects=[self.project_b.id])

    def test_filters_combined(self):
        rv1 = self._make_version(
            self.project_a, self.coll_a, "Alpha", "Common text", user=self.user_a
        )
        rv1.tag_names = ["special"]
        rv1.save()
        rv2 = self._make_version(
            self.project_a, self.coll_a, "Beta", "Common text", user=self.user_b
        )
        rv2.tag_names = ["other"]
        rv2.save()
        rv3 = self._make_version(
            self.project_pub, self.coll_pub, "Gamma", "Common text", user=self.user_a
        )
        set_current_user(self.user_a)

        res = dbutils.search_all("common", filter_projects=[self.project_a.id])["result"]
        self.assertEqual({r["rec_id"] for r in res}, {rv1.record_id, rv2.record_id})
        res = dbutils.search_all("common", filter_projects=[self.project_pub.id])["result"]
        self.assertEqual({r["rec_id"] for r in res}, {rv3.record_id})

        res = dbutils.search_all("common", filter_collections=[self.coll_a.id])["result"]
        self.assertEqual({r["rec_id"] for r in res}, {rv1.record_id, rv2.record_id})

        res = dbutils.search_all("common", filter_tags=["special"])["result"]
        self.assertEqual([r["rec_id"] for r in res], [rv1.record_id])

        res = dbutils.search_all("common", filter_users=[self.user_b.id])["result"]
        self.assertEqual([r["rec_id"] for r in res], [rv2.record_id])

        # combination
        res = dbutils.search_all(
            "common",
            filter_projects=[self.project_a.id],
            filter_tags=["special"],
            filter_users=[self.user_a.id],
        )["result"]
        self.assertEqual([r["rec_id"] for r in res], [rv1.record_id])

    def test_stats_structure(self):
        rv = self._make_version(
            self.project_a, self.coll_a, "Stats test", "Stats content", user=self.user_a
        )
        rv.tag_names = ["stat-tag"]
        rv.save()
        set_current_user(self.user_a)
        res = dbutils.search_all("stats", include_stats=True)
        stats = res["stats"]
        assert stats is not None
        self.assertTrue(any(p["id"] == self.project_a.id for p in stats["projects"]))
        self.assertTrue(any(c["id"] == self.coll_a.id for c in stats["collections"]))
        self.assertTrue(any(t["name"] == "stat-tag" for t in stats["tags"]))
        self.assertTrue(any(u["id"] == self.user_a.id for u in stats["users"]))

    def test_global_search_excludes_deleted_records(self):
        rec = Record.objects.create(
            user=self.user_a, project=self.project_a, collection=self.coll_a
        )
        RecordVersion.objects.create(
            record=rec, label="Deleted item", user=self.user_a, text="x"
        )
        rec.deleted = timezone.now()
        rec.save()
        set_current_user(self.user_a)
        res = dbutils.search_all("deleted")["result"]
        self.assertEqual([r["rec_id"] for r in res], [], "Global search should hide deleted records")

    def test_project_search_respects_deleted_by_role(self):
        """Contributors see deleted records; strangers don't."""
        rec = Record.objects.create(
            user=self.user_a, project=self.project_a, collection=self.coll_a
        )
        RecordVersion.objects.create(
            record=rec, label="Hidden", user=self.user_a, text="x"
        )
        rec.deleted = timezone.now()
        rec.save()
        set_current_user(self.user_a)
        self.assertEqual(
            [r["rec_id"] for r in dbutils.search_project(self.project_a, "hidden", contributor=True)],
            [rec.id],
        )
        set_current_user(self.user_b)
        assert [] == dbutils.search_project(self.project_a, "hidden", contributor=False)

    def test_autocomplete_hyphenated_word(self):
        rv = self._make_version(self.project_a, self.coll_a, "Protein-assay", "Text here")
        set_current_user(self.user_a)
        res = dbutils.search_all("protein-assay", autocomplete=False)
        assert [r["rec_id"] for r in res["result"]] == [rv.record_id]
        res = dbutils.search_all("protein-assay", autocomplete=True)
        assert [r["rec_id"] for r in res["result"]] == [rv.record_id]

    def test_empty_query_returns_nothing(self):
        self._make_version(self.project_a, self.coll_a, "Something", "Text here")
        set_current_user(self.user_a)
        assert [] == dbutils.search_all("")["result"]
        assert [] == dbutils.search_all("", autocomplete=True)["result"]
        assert [] == dbutils.search_project(self.project_a, "")
