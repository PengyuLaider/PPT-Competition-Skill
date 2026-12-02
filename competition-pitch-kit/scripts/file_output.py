"""Publish a verified artifact beside its temporary file without overwriting a revision."""
import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory


@contextmanager
def new_output(destination):
    destination = Path(destination).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise FileExistsError(f"已有文件，请使用新版本名：{destination}")
    with TemporaryDirectory(prefix=".pitch-", dir=destination.parent) as folder:
        staged = Path(folder) / destination.name
        yield staged
        if os.name == "nt":
            os.rename(staged, destination)
        else:
            os.link(staged, destination)
