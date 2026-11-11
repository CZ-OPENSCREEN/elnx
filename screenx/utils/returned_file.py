import base64
import logging
import os
import re

from django.conf import settings
from django.http import FileResponse, Http404, HttpRequest, HttpResponse, HttpResponseBase, StreamingHttpResponse
from django.shortcuts import render
from django.utils.http import content_disposition_header

from .file import join_path

logger = logging.getLogger(__name__)

# https://www.djangotricks.com/tricks/Jw4jNwFziSXD/

RANGE_RE = re.compile(r"bytes\s*=\s*(\d+)\s*-\s*(\d*)", re.IGNORECASE)

def file_iterator(file_path: str, chunk_size: int = 8192, offset: int = 0, length: int | None = None):
    with open(file_path, "rb") as f:
        f.seek(offset, os.SEEK_SET)
        remaining = length
        while True:
            bytes_length = (
                chunk_size
                if remaining is None
                else min(remaining, chunk_size)
            )
            data = f.read(bytes_length)
            if not data:
                break
            if remaining:
                remaining -= len(data)
            yield data


def stream_returned_file(path, abs_path, request, content_type):
    if not getattr(settings, "DEBUG", False) and not os.path.isabs(path):
        response = HttpResponse(content_type=content_type)
        response["X-Accel-Redirect"] = f"/media-secure/{path}"
        return response
    # path = str(settings.BASE_DIR / "data" / "earth.mp4")
    # content_type = "video/mp4"
    if not os.path.exists(abs_path):
        raise Http404("File not found")

    range_header = request.META.get("HTTP_RANGE", "").strip()
    range_match = RANGE_RE.match(range_header)
    size = os.path.getsize(abs_path)

    if range_match:
        first_byte, last_byte = range_match.groups()
        first_byte = int(first_byte) if first_byte else 0
        last_byte = (
            first_byte + 1024 * 1024 * 8
        )  # The max volume of the response body is 8M per piece
        if last_byte >= size:
            last_byte = size - 1
        length = last_byte - first_byte + 1
        response = StreamingHttpResponse(
            file_iterator(abs_path, offset=first_byte, length=length),
            status=206,
            content_type=content_type,
        )
        response["Content-Range"] = f"bytes {first_byte}-{last_byte}/{size}"
        response["Content-Length"] = length

    else:
        response = FileResponse(
            open(abs_path, "rb"),  # noqa: SIM115 (closed by streaming response)
            content_type=content_type
        )
    response["Accept-Ranges"] = "bytes"
    return response


_safe_inline_mime_types = {
 # hope that the JavaScript in PDFs actually can't do any IO
 'application/pdf',
 'audio/3gpp',
 'audio/3gpp2',
 'audio/aac',
 'audio/midi',
 'audio/mpeg',
 'audio/ogg',
 'audio/wav',
 'audio/webm',
 'audio/x-midi',
 'image/apng',
 'image/avif',
 'image/bmp',
 'image/gif',
 'image/jpeg',
 'image/jxl',
 'image/png',
 'image/tiff',
 'image/vnd.microsoft.icon',
 'image/webp',
 'text/csv',
 'text/plain',
 'video/3gpp',
 'video/3gpp2',
 'video/mp4',
 'video/mpeg',
 'video/ogg',
 'video/x-msvideo'}


def _svg_image_wrapper(req, img_path: str, file_name: str):
    """
    Simple HTML page containing SVG image.
    Browsers then block JS and foreignObjects are not interactive
    """

    with open(img_path, 'rb') as file:
        content = file.read()

    data_uri = "data:image/svg+xml;base64," + base64.b64encode(content).decode()
    return render(
        req, "svg_image.html",
        context={"img_src": data_uri, "title": f"SVG image {file_name}"}
    )


def maybe_safe_return_file(
    file_path: str, content_type: str, request: HttpRequest, download: bool,
    file_name: str, *, is_absolute_path=False
) -> HttpResponseBase:
    """
    returns a user-supplied attachment while trying to prevent script injection attacks.
    """
    sec_fetch_dest = request.headers.get("Sec-Fetch-Dest")
    sec_fetch_mode = request.headers.get("Sec-Fetch-Mode")
    sec_fetch_site = request.headers.get("Sec-Fetch-Site")

    if is_absolute_path:
        abs_path = file_path
    else:
        assert not os.path.isabs(file_path), "use the is_absolute_path if you are sure"
        abs_path = join_path(settings.MEDIA_ROOT, file_path)

    # disable cross-origin sharing (navigate is OK, that's a link click)
    if (
        sec_fetch_site not in {None, "same-origin", "none"} and sec_fetch_mode != "navigate"
    ):
        return HttpResponse(b"Cross-origin requests not allowed", status=400)

    # any kind of script -> no, thanks
    if sec_fetch_dest in {
        "audioworklet", "font", "manifest", "paintworklet", "script", "serviceworker",
        "sharedworker", "style", "webidentity", "worker", "xslt"
    }:
        return HttpResponse(b"This is attachment, not a script", status=400)

    csp = [
        "default-src 'none'",
        "style-src 'unsafe-inline'",
        "img-src 'self' data:",
        "form-action 'none'",
        "child-src 'none'",
        "upgrade-insecure-requests",
        "sandbox",
    ]

    if content_type == "image/svg+xml" and not download:
        if sec_fetch_dest == "document":
            # when loaded as top-level document, SVG supports JS and can contain
            # any interactive HTML through foreignObject
            # so we make a HTML page with img tag to make the SVG static
            res = _svg_image_wrapper(request, abs_path, file_name)
        else:
            res = stream_returned_file(
                file_path, abs_path, request, content_type
                if sec_fetch_dest == 'image'
                else 'application/octet-stream'
            )
    elif sec_fetch_dest == "iframe" and content_type == "text/html":
        # most sketchy part: we allow HTML in a same-site iframe, but apply
        # CSP sandboxing restrictions
        # the iframe itself is sandboxed, so we can allow inlined scripts
        # * all third-party requests are still disabled to avoid data exfiltration
        # * it is not possible to craft a link to the RecordFile component, making it
        # less useful for phishing
        # * browsers will not pre-fill passwords in sandboxed iframes
        # * while we could allow requests to 3rd party CDNs, it's better to force users
        #   to self-contain all assets for archival purposes (like we do in notebook content)
        res = stream_returned_file(file_path, abs_path, request, content_type)
        csp.append("script-src 'unsafe-inline' 'unsafe-eval'")
        csp.remove("sandbox")
        csp.append("sandbox allow-scripts")
    elif content_type in _safe_inline_mime_types:
        # probably safe to display to the user directory
        res = stream_returned_file(file_path, abs_path, request, content_type)
    else:
        # otherwise force download
        res = stream_returned_file(file_path, abs_path, request, 'application/octet-stream')
        download = True

    res["Content-Disposition"] = content_disposition_header(download, file_name) or ""
    res["X-Content-Type-Options"] = "nosniff"
    res["X-Frame-Options"] = "SAMEORIGIN"  # PDF preview
    # Allowed: * inline CSS (for SVGs, HTML coantent type is disallowed anyway)
    #          * our images, no 3rd party request can be made
    #             - Together with upgrade-insecure-requests,
    #               it should be impossible to smuggle any info out
    # Sandbox among other things prevents sessions cookies being used in the page requests
    res['Content-Security-Policy'] = ";".join(csp)
    return res


