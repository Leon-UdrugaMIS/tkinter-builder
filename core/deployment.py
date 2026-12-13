"""Portable deployment package validation and staging."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
import tempfile

from core.checksum import verify_checksum_manifest
from core.project_loader import load_project


class DeploymentManager:
    def validate(self, package_dir: str | Path) -> list[str]:
        root = Path(package_dir)
        errors = []
        if not root.is_dir():
            return [f"Package directory missing: {root}"]
        if not (root / "project.tksp").is_file():
            errors.append("Missing project.tksp")
        if not (root / "manifest.json").is_file():
            errors.append("Missing manifest.json")
        if not (root / "exports" / "application.py").is_file():
            errors.append("Missing exported application")
        errors.extend(verify_checksum_manifest(root))
        if (root / "project.tksp").is_file():
            try:
                load_project(root / "project.tksp")
            except Exception as exc:
                errors.append(f"Invalid project: {exc}")
        return errors

    def stage(self, package_dir: str | Path, staging_dir: str | Path) -> Path:
        root = Path(package_dir)
        errors = self.validate(root)
        if errors:
            raise ValueError("; ".join(errors))
        destination = Path(staging_dir)
        if destination.is_symlink():
            raise ValueError(f"Staging destination must not be a symlink: {destination}")

        resolved_root = root.resolve()
        resolved_destination = destination.resolve()
        if (
            resolved_root == resolved_destination
            or resolved_root.is_relative_to(resolved_destination)
            or resolved_destination.is_relative_to(resolved_root)
        ):
            raise ValueError("Package and staging directories must not contain one another")

        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(
            prefix=f".{destination.name}-stage-",
            dir=destination.parent,
        ) as temporary_directory:
            temporary = Path(temporary_directory)
            staged_copy = temporary / "package"
            shutil.copytree(resolved_root, staged_copy)

            previous = temporary / "previous"
            had_previous = destination.exists()
            if had_previous:
                os.replace(destination, previous)
            try:
                os.replace(staged_copy, destination)
            except OSError:
                if had_previous:
                    os.replace(previous, destination)
                raise
        return destination
