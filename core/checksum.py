"""SHA-256 checksums and package verification."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from pathlib import PurePosixPath, PureWindowsPath
import re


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
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError(f"Package contains a symlink: {path.relative_to(root).as_posix()}")
        if not path.is_file():
            continue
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
    if manifest_path.is_symlink():
        return ["Unsafe checksum manifest: symlinks are not allowed"]
    if not manifest_path.exists():
        return ["Missing checksums.json"]
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"Invalid checksums.json: {exc}"]
    if not isinstance(manifest, dict):
        return ["Invalid checksums.json: expected an object"]

    errors = []
    root_resolved = root.resolve()
    listed_files = set(manifest)
    for relative, expected in manifest.items():
        if (
            not relative
            or "\\" in relative
            or PurePosixPath(relative).is_absolute()
            or PureWindowsPath(relative).is_absolute()
            or PureWindowsPath(relative).drive
            or ".." in PurePosixPath(relative).parts
            or ".." in PureWindowsPath(relative).parts
        ):
            errors.append(f"Unsafe checksum path: {relative}")
            continue
        if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
            errors.append(f"Invalid checksum value: {relative}")
            continue

        path = root.joinpath(*PurePosixPath(relative).parts)
        try:
            resolved_path = path.resolve()
        except OSError:
            errors.append(f"Invalid checksum path: {relative}")
            continue
        if not resolved_path.is_relative_to(root_resolved) or path.is_symlink():
            errors.append(f"Unsafe checksum path: {relative}")
            continue
        if not path.is_file():
            errors.append(f"Missing file: {relative}")
            continue
        try:
            actual = file_checksum(path)
        except OSError as exc:
            errors.append(f"Unable to read checksum file {relative}: {exc}")
            continue
        if actual != expected.lower():
            errors.append(f"Checksum mismatch: {relative}")

    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root).as_posix()
        if path.is_symlink():
            errors.append(f"Package contains a symlink: {relative}")
        elif path.is_file() and relative != "checksums.json" and relative not in listed_files:
            errors.append(f"Missing checksum entry: {relative}")
    return errors
