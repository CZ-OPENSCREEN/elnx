from django.test import TestCase
from django.contrib.auth import get_user_model
from screenx.utils import (
    dictfetchall, json_dir2data, setify, group_by, dumps,
    parse_request_data, comma_splitter, tag_update, get_number,
    build_absolute_url
)
from django.http import HttpRequest
from django.contrib.contenttypes.models import ContentType
from taggit.models import Tag, TaggedItem
import json
import os
import tempfile
import shutil
import math

User = get_user_model()

class DictFetchAllTest(TestCase):
    def test_dictfetchall_empty(self):
        """Test dictfetchall with empty cursor"""
        class MockCursor:
            description = None

            def fetchall(self):
                return []

        cursor = MockCursor()
        result = dictfetchall(cursor)
        self.assertEqual(result, [])

    def test_dictfetchall_with_data(self):
        """Test dictfetchall with data"""
        class MockCursor:
            description = [('id',), ('name',)]

            def fetchall(self):
                return [(1, 'test1'), (2, 'test2')]

        cursor = MockCursor()
        result = dictfetchall(cursor)
        self.assertEqual(result, [{'id': 1, 'name': 'test1'}, {'id': 2, 'name': 'test2'}])


class JsonDir2DataTest(TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.data_dir = os.path.join(tempfile.gettempdir(), 'test_data')
        os.makedirs(self.data_dir, exist_ok=True)

        # Create test JSON files
        with open(os.path.join(self.data_dir, 'file1.json'), 'w') as f:
            json.dump({'key1': 'value1'}, f)

        with open(os.path.join(self.data_dir, 'file2.json'), 'w') as f:
            json.dump({'key2': 'value2'}, f)

        # Create list JSON files
        with open(os.path.join(self.data_dir, '_list_0_items.json'), 'w') as f:
            json.dump(['item1', 'item2'], f)

        with open(os.path.join(self.data_dir, '_list_1_items.json'), 'w') as f:
            json.dump(['item3', 'item4'], f)

    def tearDown(self):
        shutil.rmtree(self.temp_dir)
        shutil.rmtree(self.data_dir)

    def test_json_dir2data(self):
        """Test json_dir2data function"""
        result = json_dir2data('test_data')
        self.assertEqual(result['file1'], {'key1': 'value1'})
        self.assertEqual(result['file2'], {'key2': 'value2'})
        self.assertEqual(result['items'], ['item1', 'item2', 'item3', 'item4'])


class SetifyTest(TestCase):
    def test_setify_empty(self):
        """Test setify with empty list"""
        result = setify([])
        self.assertEqual(result, set())

    def test_setify_dicts(self):
        """Test setify with list of dicts"""
        data = [{'id': 1, 'name': 'test1'}, {'id': 2, 'name': 'test2'}, {'id': 1, 'name': 'test3'}]
        result = setify(data, 'id')
        self.assertEqual(result, {1, 2})

    def test_setify_objects(self):
        """Test setify with list of objects"""
        class TestObj:
            def __init__(self, id, name):
                self.id = id
                self.name = name

        data = [TestObj(1, 'test1'), TestObj(2, 'test2'), TestObj(1, 'test3')]
        result = setify(data, 'id')
        self.assertEqual(result, {1, 2})


class GroupByTest(TestCase):
    def test_group_by_empty(self):
        """Test group_by with empty list"""
        result = group_by([], 'field')
        self.assertEqual(result, {})

    def test_group_by_dicts(self):
        """Test group_by with list of dicts"""
        data = [
            {'id': 1, 'category': 'A', 'name': 'test1'},
            {'id': 2, 'category': 'B', 'name': 'test2'},
            {'id': 3, 'category': 'A', 'name': 'test3'}
        ]
        result = group_by(data, 'category')
        self.assertEqual(result['A'], [data[0], data[2]])
        self.assertEqual(result['B'], [data[1]])

    # def test_group_by_objects(self):
    #     """Test group_by with list of objects"""
    #     class TestObj:
    #         def __init__(self, id, category, name):
    #             self.id = id
    #             self.category = category
    #             self.name = name
    #
    #     data = [
    #         TestObj(1, 'A', 'test1'),
    #         TestObj(2, 'B', 'test2'),
    #         TestObj(3, 'A', 'test3')
    #     ]
    #     result = group_by(data, 'category')
    #     self.assertEqual(len(result['A']), 2)
    #     self.assertEqual(len(result['B']), 1)
    #     self.assertEqual(result['A'][0].id, 1)
    #     self.assertEqual(result['A'][1].id, 3)
    #     self.assertEqual(result['B'][0].id, 2)


class DumpsTest(TestCase):
    def test_dumps_basic(self):
        """Test dumps with basic data"""
        data = {'key': 'value', 'number': 123}
        result = dumps(data)
        self.assertEqual(json.loads(result), data)

    def test_dumps_with_datetime(self):
        """Test dumps with datetime objects"""
        from datetime import datetime
        now = datetime.now()
        data = {'date': now}
        result = dumps(data)
        self.assertIn(now.isoformat(), result)


class ParseRequestDataTest(TestCase):
    def test_parse_request_data(self):
        """Test parse_request_data function"""
        request = HttpRequest()
        request.META = {
            'CONTENT_TYPE': 'multipart/form-data; boundary=boundary',
            'CONTENT_LENGTH': '100'
        }
        request._body = b'--boundary\r\nContent-Disposition: form-data; name="field"\r\n\r\nvalue\r\n--boundary--'

        data, files = parse_request_data(request)
        self.assertEqual(data.get('field'), 'value')
        self.assertEqual(files, {})


class CommaSplitterTest(TestCase):
    def test_comma_splitter(self):
        """Test comma_splitter function"""
        result = comma_splitter('tag1, tag2,tag3 , tag4')
        self.assertEqual(result, ['tag1', 'tag2', 'tag3', 'tag4'])

    def test_comma_splitter_empty(self):
        """Test comma_splitter with empty string"""
        result = comma_splitter('')
        self.assertEqual(result, [])

    def test_comma_splitter_single(self):
        """Test comma_splitter with single tag"""
        result = comma_splitter('tag1')
        self.assertEqual(result, ['tag1'])


class TagUpdateTest(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(
            username='testuser1',
            email='test1@example.com',
            password='testpassword'
        )
        self.user2 = User.objects.create_user(
            username='testuser2',
            email='test2@example.com',
            password='testpassword'
        )

    def test_tag_update_add(self):
        """Test tag_update function to add a tag"""
        queryset = User.objects.filter(pk__in=[self.user1.pk, self.user2.pk])
        tag_update(queryset, 'test_tag', add=True)

        # Check that the tag was added to both users
        content_type = ContentType.objects.get_for_model(User)
        tag = Tag.objects.get(name='test_tag')
        tagged_items = TaggedItem.objects.filter(
            tag=tag,
            content_type=content_type,
            object_id__in=[self.user1.pk, self.user2.pk]
        )
        self.assertEqual(tagged_items.count(), 2)

    def test_tag_update_remove(self):
        """Test tag_update function to remove a tag"""
        # First add the tag
        queryset = User.objects.filter(pk__in=[self.user1.pk, self.user2.pk])
        tag_update(queryset, 'test_tag', add=True)

        # Then remove it
        tag_update(queryset, 'test_tag', add=False)

        # Check that the tag was removed
        content_type = ContentType.objects.get_for_model(User)
        tag = Tag.objects.get(name='test_tag')
        tagged_items = TaggedItem.objects.filter(
            tag=tag,
            content_type=content_type,
            object_id__in=[self.user1.pk, self.user2.pk]
        )
        self.assertEqual(tagged_items.count(), 0)


class GetNumberTest(TestCase):
    def test_get_number_valid(self):
        """Test get_number with valid input"""
        self.assertEqual(get_number('123'), 123.0)
        self.assertEqual(get_number('123.45'), 123.45)
        self.assertEqual(get_number('123', int), 123)

    def test_get_number_invalid(self):
        """Test get_number with invalid input"""
        self.assertIsNone(get_number(None))
        self.assertIsNone(get_number(''))
        self.assertIsNone(get_number('abc'))
        self.assertIsNone(get_number(float('nan')))


class BuildAbsoluteUrlTest(TestCase):
    def test_build_absolute_url(self):
        """Test build_absolute_url function"""
        with self.settings(ALLOWED_HOSTS=['example.com'], PROTOCOL='https'):
            url = build_absolute_url('admin:index')
            self.assertEqual(url, 'https://example.com/admin/')
