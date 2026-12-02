"""Initialize a competition workboard or report its actual checked milestones."""
import argparse
import csv
import os
import re
import sys
from pathlib import Path


BOARD = "竞赛工作台.md"
LEDGER = "证据台账.csv"
FIELDS = ["编号", "拟公开主张", "状态", "一手出处或原件", "页码/表/数据行", "版本/日期",
          "样本、工况与基线", "数值/单位/分母", "复算方法或摘录", "适用范围", "引用位置", "待补与负责人"]


def create_once(path, writer, encoding="utf-8"):
    try:
        with path.open("x", encoding=encoding, newline="") as stream:
            writer(stream)
    except FileExistsError:
        if not path.is_file():
            raise


def init(directory, idea):
    directory.mkdir(parents=True, exist_ok=True)
    template = (Path(__file__).resolve().parents[1] / "assets" / "workboard.md").read_text(encoding="utf-8")
    idea_cell = " ".join(idea.splitlines()).replace("|", r"\|")
    create_once(directory / BOARD, lambda stream: stream.write(template.replace("{{IDEA}}", idea_cell)))
    create_once(directory / LEDGER, lambda stream: csv.writer(stream).writerow(FIELDS), "utf-8-sig")


def status(directory):
    board = (directory / BOARD).read_text(encoding="utf-8-sig")
    section = re.search(r"^## 进度清单[^\n]*\n(.*?)(?=^## |\Z)", board, re.M | re.S)
    if not section:
        raise ValueError(f"{BOARD} 缺少“进度清单”一节")
    tasks = re.findall(r"^\s*[-*] \[([xX -])\]\s+(.+)$", section[1], re.M)
    active = [(mark, title) for mark, title in tasks if mark != "-"]
    done = sum(mark.lower() == "x" for mark, _ in active)
    total = len(active)
    filled = 10 * done // total if total else 0
    encoding = sys.stdout.encoding or "utf-8"
    try:
        "█░".encode(encoding)
        full, empty = "█", "░"
    except UnicodeEncodeError:
        full, empty = "#", "-"
    bar = full * filled + empty * (10 - filled)
    summary = f"[{bar}] {done}/{total} 项已验收，{len(tasks)-total} 项不适用"
    print(summary.encode(encoding, errors="backslashreplace").decode(encoding))
    for mark, title in active:
        if mark == " ":
            line = f"下一项　{title}"
            print(line.encode(encoding, errors="backslashreplace").decode(encoding))
            break


if __name__ == "__main__":
    if sys.platform == "win32" and not sys.stdout.isatty() and "PYTHONIOENCODING" not in os.environ:
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    start = commands.add_parser("init")
    start.add_argument("directory", type=Path)
    start.add_argument("--idea", required=True)
    commands.add_parser("status").add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.action == "init":
        init(args.directory, args.idea)
    status(args.directory)
