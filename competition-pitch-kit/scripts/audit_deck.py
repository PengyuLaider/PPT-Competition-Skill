"""Report editable objects per slide, following the presentation's actual slide order."""
import argparse
import json
import posixpath
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile


NS = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "c": "http://schemas.openxmlformats.org/drawingml/2006/chart",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
RID = f"{{{NS['r']}}}id"


def target(base, value):
    if value.startswith("/"):
        return value.lstrip("/")
    return posixpath.normpath(posixpath.join(posixpath.dirname(base), value))


def relationships(package, part):
    rel_file = posixpath.join(posixpath.dirname(part), "_rels", posixpath.basename(part) + ".rels")
    if rel_file not in package.NameToInfo:
        return {}
    return {node.attrib["Id"]: target(part, node.attrib["Target"])
            for node in ET.fromstring(package.read(rel_file))
            if node.get("TargetMode") != "External"}


def workbook_present(package, chart):
    xml = ET.fromstring(package.read(chart))
    refs = relationships(package, chart)
    return any(refs.get(node.get(RID), "") in package.NameToInfo
               for node in xml.findall(".//c:externalData", NS))


def audit(path):
    with ZipFile(path) as package:
        doc = "ppt/presentation.xml"
        refs = relationships(package, doc)
        deck = ET.fromstring(package.read(doc))
        result = []
        for number, slide in enumerate(deck.findall("p:sldIdLst/p:sldId", NS), 1):
            part = refs[slide.attrib[RID]]
            tree = ET.fromstring(package.read(part))
            shape_tree = tree.find("p:cSld/p:spTree", NS)
            if shape_tree is None:
                raise ValueError(f"第 {number} 页无对象树")
            # MC AlternateContent can hold equivalent Choice and Fallback objects.
            # Read the first Choice supplied, or its Fallback when no Choice exists.
            mc = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
            for node in shape_tree.iter(mc + "AlternateContent"):
                choices = list(node)
                keep = next((child for child in choices if child.tag == mc + "Choice"),
                            next((child for child in choices if child.tag == mc + "Fallback"), None))
                for child in choices:
                    if child is not keep:
                        node.remove(child)
            shapes = shape_tree.findall(".//p:sp", NS)
            texts = sum(any((t.text or "").strip() for t in s.findall("p:txBody//a:t", NS)) for s in shapes)
            pics = len(shape_tree.findall(".//p:pic", NS))
            frames = shape_tree.findall(".//p:graphicFrame", NS)
            connectors = len(shape_tree.findall(".//p:cxnSp", NS))
            refs_page = relationships(package, part)
            charts = [refs_page.get(c.get(RID)) for c in shape_tree.findall(".//c:chart", NS)]
            result.append({"page": number, "text_objects": texts, "other_shapes": len(shapes)-texts,
                           "pictures": pics, "groups": len(shape_tree.findall(".//p:grpSp", NS)),
                           "connectors": connectors, "charts": len(charts),
                           "charts_with_embedded_data": sum(workbook_present(package, c) for c in charts if c),
                           "tables": len(shape_tree.findall(".//a:tbl", NS)),
                           "picture_only": bool(pics and not (shapes or frames or connectors))})
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pptx", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    pages = audit(args.pptx)
    if args.json:
        print(json.dumps(pages, ensure_ascii=False, indent=2))
    else:
        for p in pages:
            print(f"p{p['page']:02}　文字对象 {p['text_objects']}　图片 {p['pictures']}　"
                  f"表格 {p['tables']}　图表 {p['charts']}（内嵌数据 {p['charts_with_embedded_data']}）"
                  + ("　仅含图片，请核对本页编辑要求" if p["picture_only"] else ""))
