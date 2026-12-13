"""Portable deployment package validation and staging."""

from __future__ import annotations

import shutil
from pathlib import Path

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
        if destination.exists():
            shutil.rmtree(destination)
        shutil.copytree(root, destination)
        return destination
