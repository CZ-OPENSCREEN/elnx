from PIL import Image, ImageOps
import cairosvg
import openpyxl
import re
# import io
# from collections import defaultdict
# import base64

from django.http import Http404

from xlsx2html.core import (
    render_table, get_cell_id, get_styles_from_cell, images_to_data
)
from xlsx2html.compat import OPENPYXL_24
# from xlsx2html.utils.image import bytes_to_datauri
from openpyxl.utils import rows_from_range, column_index_from_string
from xlsx2html.format import format_cell
# from spire.xls import Workbook
# from spire.xls.common import Stream

from . import models


def create_thumbnails(file):
    ftype, fsubtype = file.type.split("/")
    f = file.file
    if ftype == "image":
        if fsubtype == "svg+xml":
            f.seek(0)
            bs = f.read()
            # re.findall("""href=(["']).*$1""")
            for w, n in [(600, "tn_large"), (120, "tn_small")]:
                tn = cairosvg.svg2png(bytestring=bs, output_width=w)
                with open(f"{f.path}_{n}", "wb") as w:
                    w.write(tn)
        else:
            f.seek(0)
            img = Image.open(f)
            # fmt = img.format
            img = ImageOps.exif_transpose(img)

            for w, n in [(600, "tn_large"), (120, "tn_small")]:
                if img.width > w:
                    tn_img = img.resize(
                        (
                            w,
                            int(img.height * (w / img.width))
                        ),
                        Image.ANTIALIAS
                    )
                    tn_img.save(f"{f.path}_{n}", "PNG")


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


def preview_xlsx(file, sheet=None):
    wb = openpyxl.load_workbook(file.file, data_only=True)
    sheets = None
    if sheet is None:
        sheets = wb.sheetnames
        sheet = sheets[0]
    ws = wb.get_sheet_by_name(sheet)
    data = worksheet_to_data(
        ws, locale="en", default_cell_border="1px solid lightGray"  # , charts=charts  # , fs=fs
    )
    html = render_table(data, lambda x, y: True, lambda x, y: True)

    ret = {"sheet": html}
    if sheets:
        ret["sheets"] = sheets
    return ret


uuid_re = re.compile(r"[a-z0-9]{8}(?:-[a-z0-9]{4}){3}-[a-z0-9]{12}")


def extract_uuids(text):
    res = set()
    for uuid in uuid_re.findall(text):
        res.add(uuid)
    return res


def get_project_collection(kwargs):
    try:
        proj = models.Project.objects.get(pk=kwargs["project"])
        collection = None
        if "collection" in kwargs:
            collection = models.Collection.objects.get(
                pk=kwargs["collection"], project=proj
            )
        elif "collection-slug" in kwargs:
            collection = models.Collection.objects.get(
                slug=kwargs["collection-slug"], project=proj
            )
        return proj, collection
    except (models.Project.DoesNotExist, models.Collection.DoesNotExist):
        raise Http404


def is_project_supervisor(user, project):
    return models.ProjectRole.objects.filter(
        project=project, role=models.ProjectRole.Roles.supervisor, user=user
    ).count() > 0


def clean_files(ids):
    """Check files from list, if they have no reference, delete them"""
    to_del = set()
    rv2f = models.RecordVersion.files.through
    for d in ids:
        if rv2f.objects.filter(recordfile__pk=d).count() == 0:
            to_del.add(d)
    if to_del:
        print(f"DELETED {to_del}")
        models.RecordFile.objects.filter(pk__in=to_del).delete()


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
#     # res = base64.b64encode(image_stream.ToArray()).decode("utf-8")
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
