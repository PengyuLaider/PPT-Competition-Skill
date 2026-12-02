"""Place measured slide objects in a native PPTX; CSV charts retain editable data."""
import argparse
import csv
import json
import math
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

from file_output import new_output


def color(value):
    return RGBColor.from_string(value.lstrip("#").upper())


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        values = list(csv.reader(stream))
    if not values or len(values[0]) < 1 or any(len(row) != len(values[0]) for row in values):
        raise ValueError(f"CSV 必须是等宽的表格：{path}")
    return values


def style_run(run, spec, unit):
    run.font.name = spec["font"]
    props = run._r.get_or_add_rPr()
    east_asian = OxmlElement("a:ea")
    east_asian.set("typeface", spec["font"])
    props.append(east_asian)
    run.font.size = unit(spec["size_px"])
    run.font.bold = spec.get("bold", False)
    run.font.color.rgb = color(spec.get("color", "#17283F"))


def set_text(frame, value, spec, unit):
    frame.clear()
    frame.word_wrap = spec.get("wrap", True)
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = {"top": MSO_ANCHOR.TOP, "middle": MSO_ANCHOR.MIDDLE,
                             "bottom": MSO_ANCHOR.BOTTOM}[spec.get("valign", "top")]
    for i, line in enumerate(value.split("\n")):
        para = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        para.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER,
                          "right": PP_ALIGN.RIGHT}[spec.get("align", "left")]
        para.space_after = para.space_before = Pt(0)
        run = para.add_run()
        run.text = line
        style_run(run, spec, unit)


def add_chart(shapes, box, spec, root):
    data_rows = rows(root / spec["csv"])
    if len(data_rows) < 2 or len(data_rows[0]) < 2:
        raise ValueError(f"图表需要类别列、至少一个系列及其数据：{spec['csv']}")
    dataset = CategoryChartData(number_format=spec.get("number_format", "General"))
    dataset.categories = [r[0] for r in data_rows[1:]]
    for i, label in enumerate(data_rows[0][1:], 1):
        values = [float(r[i]) if r[i].strip() else None for r in data_rows[1:]]
        if not all(v is None or math.isfinite(v) for v in values):
            raise ValueError(f"{label} 有非有限数")
        dataset.add_series(label, values)
    chart_type = {"column": XL_CHART_TYPE.COLUMN_CLUSTERED, "line": XL_CHART_TYPE.LINE,
                  "bar": XL_CHART_TYPE.BAR_CLUSTERED}[spec.get("kind", "column")]
    shape = shapes.add_chart(chart_type, *box, dataset)
    chart = shape.chart
    # Use small positive IDs for both the axis definitions and their references.
    # Some renderers reject signed values and unsigned values above INT32_MAX.
    chart_xml = chart._chartSpace.chart
    axis_ids = {}
    for axis in chart_xml.iter(qn("c:axId"), qn("c:crossAx")):
        previous = axis.get("val")
        axis_ids.setdefault(previous, len(axis_ids) + 1)
        axis.set("val", str(axis_ids[previous]))
    auto_title = chart_xml.find(qn("c:autoTitleDeleted"))
    if auto_title is not None:
        auto_title.set("val", "1")
    chart.has_legend = spec.get("legend", len(data_rows[0]) > 2)
    if chart.has_legend:
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False
    if "axis_title" in spec:
        chart.value_axis.has_title = True
        chart.value_axis.axis_title.text_frame.text = spec["axis_title"]
    if "number_format" in spec:
        chart.value_axis.tick_labels.number_format = spec["number_format"]
        chart.value_axis.tick_labels.number_format_is_linked = False
    return shape


def place(shapes, items, root, unit, defaults):
    names = set()
    for item in items:
        spec = {**defaults, **item}
        kind, name = spec["type"], spec["name"]
        if not name.strip() or name in names:
            raise ValueError(f"同一层级使用独立对象名：{name}")
        names.add(name)
        if kind == "group":
            if not spec["objects"]:
                raise ValueError(f"{name} 是空组")
            shape = shapes.add_group_shape()
            place(shape.shapes, spec["objects"], root, unit, defaults)
        elif kind == "line":
            shape = shapes.add_connector(MSO_CONNECTOR.STRAIGHT, *(unit(v) for v in spec["ends"]))
            shape.line.color.rgb = color(spec.get("color", "#17283F"))
            shape.line.width = unit(spec.get("line_px", 2))
            if spec.get("end_arrow"):
                arrow = OxmlElement("a:tailEnd")
                arrow.set("type", "triangle")
                shape.line._get_or_add_ln().append(arrow)
        else:
            x, y, w, h = spec["box"]
            if min(w, h) <= 0:
                raise ValueError(f"{name} 的宽、高须大于零")
            box = tuple(unit(v) for v in (x, y, w, h))
            if kind == "text":
                shape = shapes.add_textbox(*box)
                set_text(shape.text_frame, spec["text"], spec, unit)
            elif kind == "image":
                image = root / spec["file"]
                with Image.open(image) as source:
                    iw, ih = source.size
                fit = min(w / iw, h / ih)
                dw, dh = iw * fit, ih * fit
                shape = shapes.add_picture(str(image), unit(x + (w-dw)/2), unit(y + (h-dh)/2),
                                           unit(dw), unit(dh))
            elif kind == "box":
                form = {"rect": MSO_SHAPE.RECTANGLE, "round": MSO_SHAPE.ROUNDED_RECTANGLE,
                        "ellipse": MSO_SHAPE.OVAL}[spec.get("form", "rect")]
                shape = shapes.add_shape(form, *box)
                if spec.get("fill"):
                    shape.fill.solid()
                    shape.fill.fore_color.rgb = color(spec["fill"])
                else:
                    shape.fill.background()
                if spec.get("stroke"):
                    shape.line.color.rgb = color(spec["stroke"])
                    shape.line.width = unit(spec.get("line_px", 2))
                else:
                    shape.line.fill.background()
            elif kind == "chart":
                shape = add_chart(shapes, box, spec, root)
            elif kind == "table":
                data_rows = rows(root / spec["csv"])
                shape = shapes.add_table(len(data_rows), len(data_rows[0]), *box)
                for r, values in enumerate(data_rows):
                    for c, value in enumerate(values):
                        cell = shape.table.cell(r, c)
                        cell.fill.solid()
                        cell.fill.fore_color.rgb = color(spec.get("header_fill", "#E7EFF6") if r == 0
                                                         else spec.get("fill", "#FFFFFF"))
                        set_text(cell.text_frame, value, spec, unit)
            else:
                raise ValueError(f"未知对象类型：{kind} ({name})")
        shape.name = name


def build(manifest, output):
    data = json.loads(manifest.read_text(encoding="utf-8-sig"))
    width, height = data["canvas"]
    if min(width, height, data.get("width_in", 13.333333)) <= 0 or not data["slides"]:
        raise ValueError("需要正数画布及至少一页幻灯片")
    doc = Presentation()
    doc.core_properties.author = data.get("author", "")
    doc.core_properties.last_modified_by = doc.core_properties.author
    doc.core_properties.title = data.get("title", "")
    doc.slide_width = Inches(data.get("width_in", 13.333333))
    scale = doc.slide_width / width

    def unit(value):
        return Emu(round(value * scale))

    doc.slide_height = unit(height)
    defaults = {"font": data.get("font", "Microsoft YaHei"), "size_px": data.get("size_px", 32)}
    for page in data["slides"]:
        slide = doc.slides.add_slide(doc.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = color(page.get("background", "#FFFFFF"))
        place(slide.shapes, page["objects"], manifest.resolve().parent, unit, defaults)
        if page.get("notes"):
            slide.notes_slide.notes_text_frame.text = page["notes"]
    if output.suffix.lower() != ".pptx":
        raise ValueError("目标文件名应以 .pptx 结尾")
    with new_output(output) as staged:
        doc.save(staged)
        reopened = Presentation(staged)
        if len(reopened.slides) != len(data["slides"]):
            raise ValueError("写回后的页数不符")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.manifest, args.output)
