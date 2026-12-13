"""CSV export for historical tag samples."""

from __future__ import annotations

import csv
from pathlib import Path
from data.data_history import DataHistory


def export_history(history: DataHistory, tag_id: str, path: str | Path) -> Path:
    target = Path(path)
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["timestamp", "tag_id", "value", "quality"])
        for sample in history.query(tag_id):
            writer.writerow([
                sample["timestamp"],
                tag_id,
                sample["value"],
                sample["quality"],
            ])
    return target
