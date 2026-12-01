import pytest
from django.test import TestCase
from screenx import utils
from screenx.models import User
from screenx.utils.file import join_path, sanitize_filename
from screenx.utils import (
    setify, group_by, dumps,
    parse_request_data, comma_splitter, get_number,
    build_absolute_url
)
from screenx.utils.db import dictfetchall, tag_update
import screenx.utils_user_data as user_data
from django.http import HttpRequest
from django.contrib.contenttypes.models import ContentType
from taggit.models import Tag, TaggedItem
import datetime
import json
import os
import tempfile
import shutil


class DictFetchAllTest(TestCase):
    def test_dictfetchall_empty(self):
        """Test dictfetchall with empty cursor"""
        class MockCursor:
            description = None

            def fetchall(self):
                return []

            def close(self):
                self.closed = True

        cursor = MockCursor()
        result = list(dictfetchall(cursor))  # type: ignore
        self.assertEqual(result, [])
        assert cursor.closed

    def test_dictfetchall_with_data(self):
        """Test dictfetchall with data"""
        class MockCursor:
            description = [('id',), ('name',)]
            data = ((1, 'test1'), (2, 'test2'))
            index = 0

            def fetchone(self):
                if self.index < len(self.data):
                    self.index += 1
                    return self.data[self.index - 1]
                else:
                    return None

            def close(self):
                self.closed = True

        cursor = MockCursor()
        result = list(dictfetchall(cursor))  # type: ignore
        self.assertEqual(result, [{'id': 1, 'name': 'test1'}, {'id': 2, 'name': 'test2'}])
        assert cursor.closed


class JsonDir2DataTest(TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.data_dir = os.path.join(tempfile.gettempdir(), 'test_data')
        os.makedirs(self.data_dir, exist_ok=True)

        test_files = {
            'file1': {'key1': 'value1'},
            'file2': {'key2': 'value2'},
            '_list_0_items': ['item1', 'item2'],
            '_list_1_items': ['item3', 'item4'],
        }

        for key, data in test_files.items():
            user_data.write_json_file(user_data.key_path(self.data_dir, key), data)

    def tearDown(self):
        shutil.rmtree(self.temp_dir)
        shutil.rmtree(self.data_dir)

    def test_json_dir2data(self):
        """Test json_dir2data function"""
        result = user_data.json_dir2data(os.path.join(tempfile.gettempdir(), 'test_data'))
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
        )
        self.user2 = User.objects.create_user(
            username='testuser2',
            email='test2@example.com',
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

class FileNameHandlingTest(TestCase):
    def test_path_join_ok(self):
        """Test join_path should behave equally to os.path.join"""
        roots = ["a", "..", ".", "/", "/a"]
        ok_examples = [
            ["a"],
            ["a", "b", "c"],
            ["a/", "b/", "c/"],
            ["a/x/y/../z", "b/..", "."],
            ["."],
            [],
            ["a", "../a", "x"], # maybe shouldn't work, but it's harmless
        ]
        for root in roots:
            for paths in ok_examples:
                self.assertEqual(join_path(root, *paths), os.path.normpath(os.path.join(root, *paths)), f"args={[root, *paths]}")

    def test_path_join_fail(self):
        examples = [
            "/test/x", "abc/../lala/../../other", "../hmm"
        ]
        for path in examples:
            with pytest.raises(ValueError, match="moves outside the current directory|must be a relative path"):
                join_path("/test/test/test", path)

    def test_sanitize_filename(self):
        test_cases = [
            ("test.txt", "test.txt"),
            ("/etc/passwd\n1", "etc%2Fpasswd1"),
            ("normální filename", "normální+filename"),
            ("test/file.txt", "test%2Ffile.txt"),
            ("test\\file.txt", "test%5Cfile.txt"),
            ("tëstтест.txt", "tëstтест.txt"),
            (".test.txt", "test.txt"),
            ("--version", "version"),
            ("   test.txt.  ", "test.txt"),
            ("test.txt  .", "test.txt"),
            ("test.txt ", "test.txt"),
            ("...test.txt...", "test.txt"),
            ("test..file..name.txt", "test..file..name.txt"),
            ("   test.txt   ", "test.txt"),
            ("", ""),
            (".", ""),
            ("..", ""),
            ("...", ""),
            ("-", ""),
            (" ", ""),
            ("-_-", "_-"),
            ("test@#$%.txt", "test%40%23%24%.txt"),
            ("test\tfile.txt", "testfile.txt"),
            ("test\nfile.txt", "testfile.txt"),
            ("test<>.txt", "test%3C%3E.txt"),
            ("test:*.txt", "test%3A%2A.txt"),
            ("test?|.txt", "test%3F%7C.txt"),
            # Unicode normalization: e + combining acute
            ("e\u0301", "é"),
            # cannot be combined, so it's stripped (no zalgo text, sorry)
            ("_\u0301", "_"),
            ("café\u0301.txt", "café.txt")
        ]

        for input_val, expected in test_cases:
            with self.subTest(input_val=input_val):
                self.assertEqual(sanitize_filename(input_val), expected)
                # function can be applied multiple times with the same effect
                self.assertEqual(sanitize_filename(sanitize_filename(input_val)), expected)

    def test_sanitize_filename_prefix_suffix(self):
        """Test sanitize_filename with prefix, suffix, basename, and max_len options"""
        # Test prefix and suffix
        self.assertEqual(sanitize_filename("test.txt", prefix="pre_"), "pre_test.txt")
        self.assertEqual(sanitize_filename("test.txt", suffix="_post"), "test.txt_post")
        self.assertEqual(sanitize_filename("koníček_", "file_", ".bin"), "file_koníček_.bin")
        self.assertEqual("pre_%24pecial+File%Name%26.txt_post", sanitize_filename("  .././$pecial File%Name&.txt  ", prefix="pre_", suffix="_post"))

    def test_sanitize_filename_basename(self):
        self.assertEqual(sanitize_filename("/path/to/test.txt", basename=True), "test.txt")
        self.assertEqual(sanitize_filename("../test.txt", basename=True), "test.txt")
        self.assertEqual(sanitize_filename("test.txt", basename=True), "test.txt")

    def test_sanitize_filename_max_length(self):
        long_name = "a" * 150 + ".txt"
        result = sanitize_filename(long_name)
        self.assertEqual(len(result), 100)
        self.assertTrue(result.endswith(".txt"))

class RenameDictTest(TestCase):
    def test_rename_dict_swap(self):
        result = utils.rename_dict({"a": 1, "b": 2}, a="b", b="a")
        self.assertEqual({"a": 2, "b": 1}, result)

    def test_rename_dict_preserve_other(self):
        result = utils.rename_dict({"a": 1, "other": 2}, a2="a", b="a")
        self.assertEqual({"a2": 1, "b": 1, "other": 2}, result)



class ImportFilesFinishedDirTest(TestCase):
    """Finished import directories are sorted into import/finished/YEAR/MONTH/"""

    def setUp(self):
        self.user = User.objects.create_user(username="importer")
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.import_files = utils.ImportFiles(self.user, root_dir=self.root)

    def finished(self, *fragments):
        return join_path(self.root, "import", "finished", *fragments)

    def mkdir(self, *fragments):
        path = self.finished(*fragments)
        os.makedirs(path, exist_ok=True)
        return path

    def test_finished_dir_layout(self):
        when = datetime.datetime(2024, 3, 5, 12, 34, 56)
        self.assertEqual(
            self.import_files.finished_dir("samples", when=when),
            self.finished("2024", "03", "20240305-123456_importer_samples"),
        )

    def test_complete_moves_files_to_year_month(self):
        type_dir = self.import_files.type_dir("samples")
        os.makedirs(type_dir, exist_ok=True)
        with open(join_path(type_dir, "foo.csv"), "w") as o:
            o.write("a,b\n")
        self.import_files.complete("samples", [("foo.csv", {"messages": ["ok"]})])

        dirs = list(utils.ImportFiles.iter_finished_dirs(self.root))
        self.assertEqual(len(dirs), 1)
        res_dir = dirs[0]
        now = datetime.datetime.now()
        # YEAR/MONTH of today, directory name starts with the timestamp
        self.assertEqual(
            os.path.relpath(res_dir, self.finished()).split(os.sep)[:2],
            [f"{now.year:04d}", f"{now.month:02d}"],
        )
        self.assertTrue(os.path.basename(res_dir).endswith("_importer_samples"))
        self.assertTrue(os.path.isfile(join_path(res_dir, "foo.csv")))
        self.assertTrue(os.path.isfile(join_path(res_dir, "foo.csv.json")))
        self.assertFalse(os.path.exists(join_path(type_dir, "foo.csv")))

    def test_iter_finished_dirs(self):
        nested = self.mkdir("2024", "03", "20240301-100000_importer_echo")
        flat = self.mkdir("20230101-000000_importer_samples")
        self.mkdir("2024", "03")  # empty month
        self.mkdir("random")       # not an import directory
        os.makedirs(join_path(nested, "subdir"))  # must not be descended into

        self.assertEqual(
            set(utils.ImportFiles.iter_finished_dirs(self.root)),
            {nested, flat},
        )
        self.assertEqual(list(utils.ImportFiles.iter_finished_dirs(
            join_path(self.root, "does-not-exist"))), [])

    def test_reorganize_finished_imports(self):
        from django.core.management import call_command

        flat = self.mkdir("20230101-000000_importer_samples")
        with open(join_path(flat, "foo.csv"), "w") as o:
            o.write("a,b\n")
        nested = self.mkdir("2024", "03", "20240301-100000_importer_echo")

        call_command("reorganize_finished_imports", root=self.root, dry_run=True)
        # dry run doesn't move anything
        self.assertTrue(os.path.isdir(flat))

        call_command("reorganize_finished_imports", root=self.root)
        self.assertEqual(
            set(utils.ImportFiles.iter_finished_dirs(self.root)),
            {self.finished("2023", "01", "20230101-000000_importer_samples"), nested},
        )
        # the files are moved along
        self.assertTrue(os.path.isfile(
            self.finished("2023", "01", "20230101-000000_importer_samples", "foo.csv")))
        # nothing is left in the flat layout
        self.assertFalse(os.path.exists(flat))

        # re-running is a no-op
        call_command("reorganize_finished_imports", root=self.root)
        self.assertEqual(
            set(utils.ImportFiles.iter_finished_dirs(self.root)),
            {self.finished("2023", "01", "20230101-000000_importer_samples"), nested},
        )

        # ... and can be undone (everything goes back to the flat layout,
        # the emptied YEAR/MONTH directories are removed)
        call_command("reorganize_finished_imports", root=self.root, reverse=True)
        self.assertEqual(
            set(utils.ImportFiles.iter_finished_dirs(self.root)),
            {flat, self.finished("20240301-100000_importer_echo")},
        )
        self.assertFalse(os.path.exists(self.finished("2023")))
        self.assertFalse(os.path.exists(self.finished("2024")))
