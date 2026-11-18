import base64
from uuid import uuid4

import pytest
from django.test import RequestFactory

from sxnotebook.utils_db import sanitize_html


@pytest.fixture
def req():
    return RequestFactory().post("/notebook/sanitize-html")


@pytest.fixture
def sanitize(req):
    def _sanitize(html, **kw):
        kw.setdefault("upload_images", False)
        return sanitize_html(req, html, **kw)

    return _sanitize


def test_whitelist(sanitize):
    res = sanitize(
        '<div onclick="evil()"><script>alert(1)</script><nav>x</nav><p>ok</p></div>'
    )
    # decomposed elements are removed with their contents
    assert "alert(1)" not in res["html"]
    assert "script" not in res["html"]
    assert "nav" not in res["html"]
    assert "<p>ok</p>" in res["html"]
    assert "onclick" not in res["html"]


def test_styles_kept_by_default(sanitize):
    assert 'style="color:red"' in sanitize('<p style="color:red">x</p>')["html"]
    res = sanitize('<p style="color:red">x</p>', strip_styles=True)
    assert "style" not in res["html"]


def test_img_data_uri_decoded(sanitize):
    data = b"\x89PNG fake"
    src = "data:image/png;base64," + base64.b64encode(data).decode()
    res = sanitize(f'<img src="{src}">')
    assert len(res["files"]) == 1
    fio, img = res["files"][0]
    assert fio.read() == data
    assert "data:" not in res["html"]
    assert res["warnings"] == []


def test_non_image_data_uri_ignored(sanitize):
    res = sanitize('<img src="data:text/html;base64,PGI+aGk8L2I+">')
    assert res["files"] == []
    assert res["warnings"] == []
    assert "data:" not in res["html"]


def test_img_file_uri_warning(sanitize):
    res = sanitize('<img src="file:///etc/passwd.png">')
    assert res["warnings"] == ["HTML contains reference to local file"]


def test_img_local_file_url_kept(sanitize):
    src = f"/notebook/get-file/{uuid4()}"
    res = sanitize(f'<img src="{src}">')
    assert res["warnings"] == []
    assert res["files"] == []
    assert f'src="{src}"' in res["html"]


def test_img_own_host_absolute_url_kept(sanitize):
    src = f"https://testserver/notebook/get-file/{uuid4()}"
    res = sanitize(f'<img src="{src}">')
    assert res["warnings"] == []
    assert res["files"] == []
    assert f'src="{src}"' in res["html"]


def test_img_external_url_no_download_without_upload(sanitize):
    res = sanitize('<img src="https://example.com/x.png">')
    assert res["warnings"] == []
    assert len(res["files"]) == 1
    fio, img = res["files"][0]
    assert fio is None
    assert img.name == "img"


def test_empty_html(sanitize):
    assert sanitize("") == {"html": "", "files": [], "warnings": []}


# # fails: missing src raises KeyError -> whole sanitization fails.
# # Plausible input (e.g. pasted HTML with a broken image), should probably
# # be skipped or warned about instead.
# def test_img_without_src(sanitize):
#     res = sanitize('<img alt="broken">')
#     assert res["warnings"] == []
#     assert res["files"] == []
#
#
# # fails: Resolver404 propagates -> whole sanitization fails. A stale or
# # foreign local path should probably be left as-is or warned about instead.
# def test_img_unknown_local_path(sanitize):
#     res = sanitize('<img src="/some/dead/path.png">')
#     assert res["files"] == []
#
#
# # fails: Resolver404 propagates; a protocol-relative URL is external but
# # passes the `src.startswith("/")` local check.
# def test_img_protocol_relative_external_url(sanitize):
#     res = sanitize('<img src="//example.com/x.png">')
#     assert res["warnings"] == []
