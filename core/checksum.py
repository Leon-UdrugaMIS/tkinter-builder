"""SHA-256 checksums and package verification."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


def file_checksum(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def create_manifest(directory: str | Path) -> dict[str, str]:
    root = Path(directory)
    if not root.is_dir():
        raise NotADirectoryError(root)
    manifest = {}
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        relative = path.relative_to(root).as_posix()
        if relative != "checksums.json":
            manifest[relative] = file_checksum(path)
    return manifest


def write_checksum_manifest(directory: str | Path) -> Path:
    root = Path(directory)
    manifest = create_manifest(root)
    output = root / "checksums.json"
    output.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return output


def verify_checksum_manifest(directory: str | Path) -> list[str]:
    root = Path(directory)
    manifest_path = root / "checksums.json"
    if not manifest_path.exists():
        return ["Missing checksums.json"]
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"Invalid checksums.json: {exc}"]

    errors = []
    for relative, expected in manifest.items():
        path = root / relative
        if not path.is_file():
            errors.append(f"Missing file: {relative}")
            continue
        actual = file_checksum(path)
        if actual != expected:
            errors.append(f"Checksum mismatch: {relative}")
    return errors
