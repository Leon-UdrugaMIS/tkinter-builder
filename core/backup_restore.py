"""Project backup and restore helpers."""

from __future__ import annotations

import shutil
import time
from pathlib import Path


def create_backup(project_path: str | Path, backup_dir: str | Path) -> Path:
    source = Path(project_path)
    if not source.is_file():
        raise FileNotFoundError(source)
    destination_dir = Path(backup_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    destination = destination_dir / f"{source.stem}-{stamp}{source.suffix}"
    shutil.copy2(source, destination)
    return destination


def restore_backup(backup_path: str | Path, project_path: str | Path) -> Path:
    source = Path(backup_path)
    if not source.is_file():
        raise FileNotFoundError(source)
    destination = Path(project_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    return destination
