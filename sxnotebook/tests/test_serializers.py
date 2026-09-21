from django_utils.middleware import set_current_user
from django.utils import timezone
from django.test import TestCase
from screenx.models import Project, User
from sxnotebook.models import Collection, Record, RecordVersion
from sxnotebook.api.serializers import has_concept


class HasConceptTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("user")
        self.project = Project.objects.create(
            name="P", access=Project.AccessChoices.private
        )
        self.coll = Collection.objects.create(name="C", slug="c", project=self.project)
        set_current_user(self.user)

    def _record(self, **kw):
        kw.setdefault("user", self.user)
        kw.setdefault("project", self.project)
        kw.setdefault("collection", self.coll)
        rec = Record.objects.create(**kw)
        RecordVersion.objects.create(
            record=rec, label="l", user=rec.user, concept=rec.concept
        )
        return rec

    def _revision_concept(self, rec, user=None):
        RecordVersion.objects.create(
            record=rec, label="l", user=user or self.user, concept=True
        )

    def test_flags(self):
        self._record(concept=True)
        assert has_concept(self.project.pk) == {self.coll.pk: (True, False)}
        self._revision_concept(self._record())
        assert has_concept(self.project.pk) == {self.coll.pk: (True, True)}

    def test_filters_user_project_deleted(self):
        other = Project.objects.create(name="O", access=Project.AccessChoices.private)
        self._record(concept=True, user=User.objects.create_user("b"))
        self._record(concept=True, project=other, collection=None)
        self._record(concept=True, deleted=timezone.now())
        self._revision_concept(self._record(), user=User.objects.create_user("c"))
        assert has_concept(self.project.pk) == {}

    def test_instance_ids(self):
        coll2 = Collection.objects.create(name="C2", slug="c2", project=self.project)
        self._record(concept=True)
        self._record(collection=coll2, concept=True)
        self._record(collection=None, concept=True)
        res = has_concept(self.project.pk, [self.coll.pk])
        assert res == {self.coll.pk: (True, False)}
        # empty list matches all records, including ones without a collection
        assert len(has_concept(self.project.pk, [])) == 3
