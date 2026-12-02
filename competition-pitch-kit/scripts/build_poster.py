"""Build an RGB proof or layered PSD from a bottom-to-top, pixel-coordinate manifest."""
import argparse
import json
import math
import shutil
import subprocess
from itertools import count
from pathlib import Path

from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFont

from file_output import new_output


def integer_pair(value):
    if not isinstance(value, list) or len(value) != 2 or not all(type(i) is int for i in value):
        raise ValueError(f"需要两个整数坐标：{value}")
    return tuple(value)


def text_ink(item, root):
    x, y = integer_pair(item["baseline"])
    value = item["text"]
    if not isinstance(value, str) or not value.strip() or "\n" in value or "\r" in value:
        raise ValueError("本工具按单行写原生文字，多行请按行编排")
    size = item["size_px"]
    if type(size) is not int or size <= 0:
        raise ValueError("size_px 须为正整数")
    rgb = ImageColor.getrgb(item["color"])
    if len(rgb) != 3:
        raise ValueError("使用 RGB 文字颜色")
    info = {"text": value, "transform": [1, 0, 0, 1, x, y], "shapeType": "point",
            "style": {"font": {"name": item["ps_name"]}, "fontSize": size,
                      "fillColor": dict(zip(("r", "g", "b"), rgb))}}
    if "file" in item:
        with Image.open(root / item["file"]) as source:
            return source.convert("RGBA"), integer_pair(item["xy"]), info
    font = ImageFont.truetype(str(root / item["font_file"]), size, index=item.get("font_index", 0))
    left, top, right, bottom = font.getbbox(value, anchor="ls")
    image = Image.new("RGBA", (max(1, right-left), max(1, bottom-top)))
    ImageDraw.Draw(image).text((-left, -top), value, font=font, fill=(*rgb, 255), anchor="ls")
    return image, (x+left, y+top), info


def compose(spec, root, working, write_pixels):
    width, height = integer_pair([spec["width"], spec["height"]])
    if not (1 <= width <= 30000 and 1 <= height <= 30000):
        raise ValueError("当前输出为标准 PSD，画布每边应在 1 至 30000 像素内")
    ppi = spec["ppi"]
    if not isinstance(ppi, (float, int)) or not math.isfinite(ppi) or not 0 < ppi < 65536:
        raise ValueError("ppi 应为正数且适合 PSD 分辨率字段")
    Image.MAX_IMAGE_PIXELS = max(Image.MAX_IMAGE_PIXELS or 0, width * height)
    canvas = Image.new("RGBA", (width, height))
    serial = count()

    def save_raw(image):
        name = f"layer-{next(serial)}.rgba"
        if write_pixels:
            (working / name).write_bytes(image.tobytes())
        return {"raw": name, "width": image.width, "height": image.height}

    def prepare(items, parent_visible=True):
        if not isinstance(items, list) or not items:
            raise ValueError("每个画布或图层组至少需要一个对象")
        prepared, names = [], set()
        for item in items:
            name = item["name"]
            if not isinstance(name, str) or not name.strip() or name in names:
                raise ValueError(f"同组内的对象应有不同且非空的名字：{name}")
            names.add(name)
            hidden = item.get("hidden", False)
            if type(hidden) is not bool:
                raise ValueError(f"{name} 的 hidden 须为布尔值")
            record = {"name": name, "hidden": hidden}
            visible = parent_visible and not hidden
            if "children" in item:
                expected = {"name", "hidden", "children"}
                record["children"] = prepare(item["children"], visible)
            else:
                expected = {"name", "hidden", "file", "xy"}
                if "text" in item:
                    expected.update({"text", "baseline", "ps_name", "font_file", "font_index", "size_px", "color"})
                    image, (x, y), record["text"] = text_ink(item, root)
                else:
                    with Image.open(root / item["file"]) as source:
                        image = source.convert("RGBA")
                    x, y = integer_pair(item["xy"])
                if visible:
                    canvas.alpha_composite(image, (x, y))
                record.update(save_raw(image), left=x, top=y)
            extra = item.keys() - expected
            if extra:
                raise ValueError(f"{name} 含此写入器不支持的图层属性：{sorted(extra)}")
            prepared.append(record)
        return prepared

    layers = prepare(spec["layers"])
    return canvas, {**save_raw(canvas), "layers": layers, "ppi": ppi}


def compare(canvas, reference):
    with Image.open(reference) as source:
        if source.size != canvas.size:
            raise ValueError(f"定稿与画布尺寸不同：{source.size} / {canvas.size}")
        diff = ImageChops.difference(canvas, source.convert("RGBA"))
    channels = diff.split()
    strongest = channels[0]
    for band in channels[1:]:
        strongest = ImageChops.lighter(strongest, band)
    changed = canvas.width * canvas.height - strongest.histogram()[0]
    print(f"与定稿不同的像素数 {changed}；最大 RGBA 通道差 {strongest.getextrema()[1]}")
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path, help="新的 .png 预览或 .psd 源文件")
    parser.add_argument("--reference", type=Path, help="已确认的同尺寸 PNG")
    parser.add_argument("--exact", action="store_true", help="与定稿有像素差异时停止输出")
    parser.add_argument("--node", help="Node.js 可执行文件路径")
    args = parser.parse_args()
    suffix = args.output.suffix.lower()
    if suffix not in {".png", ".psd"} or (args.exact and not args.reference):
        parser.error("指定 PNG 或 PSD 输出；--exact 需要 --reference")
    spec = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    with new_output(args.output) as staged:
        canvas, data = compose(spec, args.manifest.resolve().parent, staged.parent, suffix == ".psd")
        if args.reference and compare(canvas, args.reference) and args.exact:
            raise ValueError("定稿比对未通过，请核对底图、文字外观、坐标和图层顺序")
        if suffix == ".png":
            canvas.save(staged, dpi=(spec["ppi"], spec["ppi"]))
        else:
            node = args.node or shutil.which("node")
            if not node:
                raise RuntimeError("使用 --node 指定工作区依赖中的 Node.js")
            manifest = staged.parent / "prepared.json"
            manifest.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            subprocess.run([node, str(Path(__file__).with_name("psd_io.cjs")), "write",
                            str(manifest), str(staged)], check=True)


if __name__ == "__main__":
    main()
