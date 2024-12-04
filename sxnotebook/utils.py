from PIL import Image, ImageOps
from wand.image import Image as wima
from typing import BinaryIO
# import cairosvg
import openpyxl
import re
import io
import quopri
import base64
import html2text
import csv
import os
from tempfile import TemporaryDirectory, NamedTemporaryFile
import subprocess
import ffmpeg

from bs4 import BeautifulSoup
from bs4.element import Tag
# import matplotlib.pyplot as plt
from matplotlib.figure import Figure

# import io
from collections import defaultdict

from xlsx2html.core import (
    render_table, get_cell_id, get_styles_from_cell, images_to_data
)
from xlsx2html.compat import OPENPYXL_24
# from xlsx2html.utils.image import bytes_to_datauri
from openpyxl.utils import rows_from_range, column_index_from_string
from xlsx2html.format import format_cell
# from spire.xls import Workbook
# from spire.xls.common import Stream

from django.utils.functional import cached_property


COLLECTION_FILEDS = [
    "id", "url", "is_root_node", "is_leaf_node", "tags",
    "parent_id", "name", "slug", "created", "summary", "has_concept"
]
RECORD_VERSION_FIELDS = ["files", "signed_by", "user", "tags", "user_groups", "metadata"]
RECORD_FIELDS = ["latest", "has_concept", "comments"]


unsupported_img = {"tiff"}


def create_thumbnails(file, json_data=None, save=True):
    ftype, fsubtype = file.type.split("/")
    f = file.file
    res = {}
    if ftype == "image":
        fallback_conversion = False
        if fsubtype == "svg+xml":
            pass
            # f.seek(0)
            # bs = f.read()
            # for w, n in [(600, "tn_large"), (120, "tn_small")]:
            #     fpath = f"{f.path}_{n}"
            #     if os.path.exists(fpath):
            #         continue
            #     tn = cairosvg.svg2png(bytestring=bs, output_width=w)
            #     img = Image.open(io.BytesIO(tn))
            #     img = img.convert("RGB")
            #     img.save(fpath, "JPEG", optimize=True)
            #     # with open(f"{f.path}_{n}", "wb") as w:
            #     #     w.write(tn)
        else:
            f.seek(0)
            try:
                img = Image.open(f)
                img = ImageOps.exif_transpose(img)
                img = img.convert("RGB")
            except OSError:
                # in case of error during opening of transposing image, use wand to convert to PNG
                # and consider image as unsupported
                try:
                    f.seek(0)
                    bio = io.BytesIO()
                    wimg = wima(file=f)
                    wimg.format = "png"
                    wimg.save(bio)
                    img = Image.open(bio)
                    img = ImageOps.exif_transpose(img)
                    img = img.convert("RGB")
                    fallback_conversion = True
                except Exception as e:
                    with open(os.path.join(f"{f.path}_tn_none"), "w") as w:
                        w.write(str(e))
                    return
            # fmt = img.format

            for w, n in [(600, "tn_large"), (120, "tn_small")]:
                if save:
                    fpath = f"{f.path}_{n}"
                    if os.path.exists(fpath):
                        continue
                if img.width > w:
                    try:
                        tn_img = img.resize(
                            (
                                w,
                                int(img.height * (w / img.width))
                            ),
                            Image.LANCZOS
                        )
                        if save:
                            tn_img.save(fpath, "JPEG", optimize=True)
                        else:
                            rio = io.BytesIO()
                            tn_img.save(rio, "JPEG", optimize=True)
                            res[n] = rio
                    except Exception as e:
                        print(e)
                        pass
            if fsubtype in unsupported_img or fallback_conversion:
                if save:
                    fpath = f"{f.path}_tn_full"
                    if not os.path.exists(fpath):
                        img.save(fpath, "JPEG", optimize=True)
                else:
                    rio = io.BytesIO()
                    img.save(rio, "JPEG", optimize=True)
                    res["tn_full"] = rio
    if not save:
        return res
    if json_data:
        with open(f"{f.path}_json", "w") as w:
            w.write(json_data)


def worksheet_to_data(ws, locale=None, fs=None, default_cell_border="none", charts=None):
    merged_cell_map = {}
    if OPENPYXL_24:
        merged_cell_ranges = ws.merged_cell_ranges
        excluded_cells = set(ws.merged_cells)
    else:
        merged_cell_ranges = [cell_range.coord for cell_range in ws.merged_cells.ranges]
        excluded_cells = set(
            [
                cell
                for cell_range in merged_cell_ranges
                for rows in rows_from_range(cell_range)
                for cell in rows
            ]
        )

    for cell_range in merged_cell_ranges:
        cell_range_list = list(ws[cell_range])
        m_cell = cell_range_list[0][0]

        colspan = len(cell_range_list[0])
        rowspan = len(cell_range_list)
        merged_cell_map[m_cell.coordinate] = {
            "attrs": {
                "colspan": None if colspan <= 1 else colspan,
                "rowspan": None if rowspan <= 1 else rowspan,
            },
            "cells": [c for rows in cell_range_list for c in rows],
        }

        excluded_cells.remove(m_cell.coordinate)

    max_col_number = 0

    images = images_to_data(ws)
    for k, chrs in (charts or {}).items():
        images[k].extend(chrs)

    # images.update(charts or {}:)
    img_maxrow = 0
    img_maxcol = 0
    for col, row in images.keys():
        img_maxrow = max(row, img_maxrow)
        img_maxcol = max(col, img_maxcol)

    data_list = []
    for row_i, row in enumerate(
        ws.iter_rows(
            max_row=max(ws.max_row, img_maxrow),
            max_col=max(ws.max_column, img_maxcol)
        )
    ):
        data_row = []
        data_list.append(data_row)
        for col_i, cell in enumerate(row):
            row_dim = ws.row_dimensions[cell.row]

            if cell.coordinate in excluded_cells or row_dim.hidden:
                continue

            if col_i > max_col_number:
                max_col_number = col_i

            height = 19

            if row_dim.customHeight:
                height = round(row_dim.height, 2)

            f_cell = None
            if fs:
                f_cell = fs[cell.coordinate]

            cell_data = {
                "column": cell.column,
                "row": cell.row,
                "value": cell.value,
                "formatted_value": format_cell(cell, locale=locale, f_cell=f_cell),
                "attrs": {"id": get_cell_id(cell)},
                "style": {"height": f"{height}pt"},
            }
            merged_cell_info = merged_cell_map.get(cell.coordinate, {})
            if merged_cell_info:
                cell_data["attrs"].update(merged_cell_info["attrs"])
            cell_data["style"].update(
                get_styles_from_cell(cell, merged_cell_info, default_cell_border)
            )
            data_row.append(cell_data)

    col_list = []
    max_col_number += 1

    column_dimensions = sorted(
        ws.column_dimensions.items(), key=lambda d: column_index_from_string(d[0])
    )

    for col_i, col_dim in column_dimensions:
        if not all([col_dim.min, col_dim.max]):
            continue
        width = 0.89
        if col_dim.customWidth:
            width = round(col_dim.width / 10.0, 2)
        col_width = 96 * width

        for _ in range((col_dim.max - col_dim.min) + 1):
            max_col_number -= 1
            col_list.append(
                {
                    "index": col_dim.index,
                    "hidden": col_dim.hidden,
                    "style": {"width": "{}px".format(col_width)},
                }
            )
            if max_col_number < 0:
                break
    return {"rows": data_list, "cols": col_list, "images": images}


def preview_xlsx(file: BinaryIO, sheet: str = None) -> str:
    wb = openpyxl.load_workbook(file.file, data_only=True)
    sheets = None
    if sheet is None:
        sheets = wb.sheetnames
        sheet = sheets[0]
    ws = wb.get_sheet_by_name(sheet)
    data = worksheet_to_data(
        ws, locale="en", default_cell_border="1px solid lightGray"  # , charts=charts  # , fs=fs
    )
    truncated = False
    if len(data["rows"]) > 500:
        data["rows"] = data["rows"][:500]
        truncated = True

    html = render_table(data, lambda x, y: True, lambda x, y: True)
    if truncated:
        soup = BeautifulSoup(html, features="lxml")
        ltr = soup.find_all("tr")[-1]
        ltr_clone = BeautifulSoup(str(ltr), features="lxml").body.contents[0]
        span = 0
        for idx, td in enumerate(ltr_clone.find_all("td")):
            span_inc = td.attrs.get("colspan") or 1
            if idx > 0:
                td.decompose()
            span += span_inc
        ftd = ltr_clone.find("td")
        if not ftd:
            ftd = soup.new_tag("td")
            ltr_clone.append(ftd)
        # print(ftd, ltr_clone)
        ftd.attrs["colspan"] = span

        ftd.string = "Table truncated..."
        if "style" not in ftd.attrs:
            ftd.attrs["style"] = ""
        ftd["style"] += ";background-color: yellow; font-weight: bold"
        ltr.parent.append(ltr_clone)
        html = str(soup)

    ret = {"sheet": html}
    if sheets:
        ret["sheets"] = sheets
    return ret


def preview_csv(file: BinaryIO, limit: int = 500) -> dict:
    content = file.file.read().decode("utf-8")
    sio = io.StringIO(content)
    sniffer = csv.Sniffer()
    try:
        dialect = sniffer.sniff(sio.getvalue())
    except Exception:
        dialect = "excel"

    # file.seek(0)
    header = sniffer.has_header(sio.read(1024 * 10))
    sio.seek(0)
    rows = []
    thead = ""
    if header:
        tds = []
        reader = csv.DictReader(sio, dialect=dialect)
        for h in reader.fieldnames:
            tds.append(f"<td style='font-weight: bold;'>{h}</td>")
        thead = f"<thead><tr>{''.join(tds)}</tr></thead>"

    else:
        reader = csv.reader(sio, dialect=dialect)

    def vals(row):
        if header:
            for f in reader.fieldnames:
                yield row[f]
        else:
            for r in row:
                yield r

    for idx, r in enumerate(reader):
        tds = []
        for v in vals(r):
            tds.append(f"""<td
                style="border: 1px solid lightGray;border-collapse: collapse;"
            >{v}</td>""")

        rows.append(f"<tr>{''.join(tds)}</tr>")
        if limit and idx >= limit:
            rows.append(f"""<tr><td
                style="border: 1px solid lightGray;border-collapse: collapse;
                    font-weight: bold;background-color: yellow;"
                colspan="{len(r)}"
            >Table truncated...</td><tr>""")
            break

    table = f"""<table
        style="border-collapse: collapse" border="0"
    >{thead}<tbody>{''.join(rows)}</tbody></table>"""
    return {"sheet": table, "sheets": ["csv"]}


uuid_re = re.compile(r"[a-z0-9]{8}(?:-[a-z0-9]{4}){3}-[a-z0-9]{12}")


def extract_uuids(text):
    res = set()
    for uuid in uuid_re.findall(text):
        res.add(uuid)
    return res


def html_text(html):
    h2t = html2text.HTML2Text()
    ignore = [
        "links", "mailto_links", "anchors", "images", "emphasis", "tables"
    ]
    for i in ignore:
        setattr(h2t, f"ignore_{i}", True)
    h2t.body_width = 0
    h2t.mark_code = False
    h2t.single_line_break = True
    return h2t.handle(html)


class MHTMLParser(object):
    def __init__(self, of):
        self.file = of
        self.boundary = None
        self.headers = {}
        self.parts = []
        self.headers.update(self.parse_header())
        self.body = self.parse_body()
        self.eof = False
        while not self.eof:
            headers = self.parse_header()
            body = self.parse_body()
            part = {
                "headers": headers,
                "body": self.decode_body(body, headers.get(b"Content-Transfer-Encoding")),
            }
            self.parts.append(part)

    @cached_property
    def boundary_re(self):
        # if getattr(self, "_boundary_re", False):
        #     return self._boundary_re
        if not self.boundary:
            raise ValueError("Boudary not set")
        return re.compile(
            b"".join([b"^--", self.boundary, b"(--)?$"])
        )

    def parse_header(self):
        res = {}
        while True:
            line = self.file.readline()
            if re.match(rb"^[\s]*$", line):
                break
            k, v = line.split(b": ")
            v = v.strip()
            res[k] = v
            if not self.boundary and k.lower() == b"content-type":
                for val in v.split(b";"):
                    val = val.strip()
                    match = re.match(rb"boundary=[\"'](.*)[\"']", val)
                    if match:
                        self.boundary = match.group(1)
        return res

    def parse_body(self):
        lines = []
        while True:
            line = self.file.readline()
            if not line:
                self.eof = True
                return
            line = line.strip()
            bmatch = self.boundary_re.match(line)
            if bmatch:
                if bmatch.group(1):
                    self.eof = True
                break
            # elif not line:
            #     break
            else:
                lines.append(line)
        return b"\n".join(lines)

    def decode_body(self, body, encoding):
        if encoding == b"base64":
            body = re.sub(b"\n", b"", body)
            return base64.b64decode(body)
        elif encoding == b"quoted-printable":
            return quopri.decodestring(body)
        print(f"Unsupported encoding '{encoding}'")
        return body


# https://gist.github.com/gmarull/dcc8218385014559c1ca46047457c364
def tex2svg(formula, fontsize=14, dpi=300):
    """Render TeX formula to SVG.
    Args:
        formula (str): TeX formula.
        fontsize (int, optional): Font size.
        dpi (int, optional): DPI.
    Returns:
        str: SVG render.
    """
    output = io.BytesIO()
    try:
        fig = Figure(figsize=(0.01, 0.01))
        fig.text(0, 0, r'${}$'.format(formula), fontsize=fontsize)

        fig.savefig(output, dpi=dpi, transparent=True, format='svg',
                    bbox_inches='tight')
        # plt.close(fig)

    except ValueError as err:
        fig = Figure(figsize=(0.01, 0.01))
        fig.text(0, 0, str(f"ValueError:\n{err}"), fontsize=10)

        fig.savefig(output, dpi=dpi, transparent=True, format='svg',
                    bbox_inches='tight')

    output.seek(0)
    return output.read()


class Html2Fragment(object):

    def __init__(self, soup):
        self.soup = soup

    def prop_filter(self, prop, val):
        if prop.startswith("mso-"):
            return False
        return True

    def process_border(self, val):
        try:
            size, style, color = val.split(" ")
            if style == "hairline":
                style = "dotted"
            if color == "windowtext":
                color = "black"
            return f"{size} {style} {color}"
        except Exception:
            return val

    PROCESS_PROP = {
        "border": "process_border",
        "border-top": "process_border",
        "border-right": "process_border",
        "border-bottom": "process_border",
        "border-left": "process_border",
    }

    def process_property(self, prop, val):
        if prop in self.PROCESS_PROP:
            return getattr(self, self.PROCESS_PROP[prop])(val)
        return val

    def get_properties(self, content):
        for p, v in re.findall(r"([a-zA-Z-]+)\s*:\s*([ \.#a-zA-Z0-9-\(\)\"\']+)\s*;?", content):
            v = v.strip("\"'")
            if self.prop_filter(p, v):
                yield p, self.process_property(p, v)

    def get_selectors(self, content):
        res = defaultdict(lambda: defaultdict(defaultdict))
        for sels, props in re.findall(r"([^{}\s;]+)\s*({.*?})", content, re.S):
            for sel in sels.split(","):
                tp = None
                if sel.startswith("."):
                    tp = "class"
                    sel = sel[1:]
                elif re.match("[a-zA-Z]", sel[0]):
                    tp = "element"
                else:
                    continue

                for p, v in self.get_properties(props):
                    res[tp][sel][p] = v
        return res

    def iter_element(self, el):
        for e in el.children:
            if isinstance(e, Tag):
                estyles = e.get("style")
                if estyles:
                    if not estyles.endswith(";"):
                        estyles = f"{estyles};"
                    estyles = self.get_properties(estyles)

                else:
                    estyles = {}
                styles = {
                    **self.css["element"][e.name]
                }
                for cl in e.get("class") or []:
                    # print(e.name, cl, self.css["class"][cl])
                    styles.update(self.css["class"][cl])
                styles.update(estyles)
                if styles:
                    inline_styles = "".join([
                        f"{k}:{v};" for k, v in styles.items()
                    ])
                    # print(e.name, inline_styles)
                    e.attrs["style"] = inline_styles
                    # print(e.name, inline_styles)
                # print(e.name, e.get("class"), estyles)
                self.iter_element(e)

    def get_fragment(self):
        # with open("clipboard.html", "r") as html:
        #     soup = BeautifulSoup(html.read(), "html.parser")
        scs = []
        for style in self.soup.find_all("style"):
            scs.extend(style.contents)
        # style = self.soup.find("style")
        sc = "".join(scs)
        self.css = self.get_selectors(sc)
        self.iter_element(self.soup)
        return self.soup.body
        return "".join([str(c) for c in self.soup.body.contents])


def libre_convert(f, convert_to="pdf"):
    with TemporaryDirectory() as rd:
        subprocess.run([
            "libreoffice", "--convert-to", "pdf", "--outdir", rd,
            f.path
        ])
        _, fname = os.path.split(f.name)
        fn, _ = os.path.splitext(fname)
        with open(os.path.join(rd, f"{fn}.{convert_to}"), "rb") as o:
            return o.read()


def convert_videos(files):
    res = []
    errors = []
    for f in files:
        name, ext = os.path.splitext(f.name)
        with NamedTemporaryFile(
            prefix="screenx-video-convert-input_", suffix=ext
        ) as tf, NamedTemporaryFile(
            prefix="screenx-video-convert-output_", suffix=".mp4"
        ) as tfres:
            tf.write(f.read())
            probe = ffmpeg.probe(tf.name)
            vs = None
            pad = False
            for s in probe["streams"]:
                if s["codec_type"] == "video":
                    vs = s
                    break
            if vs:
                # if one dimension if not divisible by 2, scale it a little
                # otherwise we got an error
                w, h = vs["width"], vs["height"]
                if w % 2 != 0 or h % 2 != 0:
                    pad = True
            duration = float(probe["format"]["duration"])
            try:
                ffmp_obj = (
                    ffmpeg
                    .input(tf.name)
                )
                if pad:
                    ffmp_obj = ffmp_obj.filter("pad", "ceil(iw/2)*2", "ceil(ih/2)*2")
                ffmp_obj = ffmp_obj.output(
                    tfres.name,
                    **{"bufsize": "1M", "maxrate": int((1024**2 * 30 * 8) / duration)},
                ).global_args("-y")
                ffmp_obj.run(quiet=True)
            except Exception:
                errors.append(f"An error occured during video conversion of file {f.name}")
                continue

            tfres.seek(0)
            res_size = os.path.getsize(tfres.name)
            if res_size > 1024**2 * 25:
                errors.append(
                    f"File {f.name} after conversion still exceeds file size limit of 25 MB"
                )
            # else:
            iores = io.BytesIO(tfres.read())
            iores.name = f"{name}.mp4"
            iores.content_type = "video/mp4"
            res.append(iores)
    return res, errors


#  FAILED attempt to render charts

# sworkbook = Workbook()
# file.file.seek(0)
# fstream = Stream(file.file.read())
# sworkbook.LoadFromStream(fstream)

# sws = sworkbook.Worksheets[wb.sheetnames.index(sheet)]
# charts = defaultdict(list)
# for ch in sws.Charts:
#     chart_image = ch.SaveToImage()
#     image_stream = Stream()
#     chart_image.Save(image_stream, chart_image.RawFormat.get_Png())
#     charts[(ch.LeftColumn, ch.TopRow)].append({
#         "col": ch.LeftColumn,
#         "row": ch.TopRow,
#         "offset": {"x": ch.Left, "y": ch.Top},
#         "width": ch.Width,
#         "height": ch.Height,
#         "src": bytes_to_datauri(io.BytesIO(image_stream.ToArray()), "chart.png"),
#         "style": {
#             "margin-left": f"{ch.Left}px",
#             "margin-top": f"{ch.Top}px",
#             "position": "absolute"
#         }
#     })
