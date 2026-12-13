"""Package project files into an export directory."""

from __future__ import annotations

import shutil
from pathlib import Path
from core.runtime_exporter import export_runtime

from core.project import Project
from core.project_manifest import ProjectManifest
from core.checksum import write_checksum_manifest
import tarfile


def package_project(project: Project, output_dir: str | Path) -> Path:
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    project.save(destination / "project.tksp")
    ProjectManifest(project.name).save(destination / "manifest.json")
    (destination / "backend").mkdir(exist_ok=True)
    (destination / "logs").mkdir(exist_ok=True)
    (destination / "exports").mkdir(exist_ok=True)
    export_runtime(project, destination / "exports" / "application.py")
    write_checksum_manifest(destination)
    return destination


def create_deployment_archive(project: Project, archive_path: str | Path) -> Path:
    archive = Path(archive_path)
    archive.parent.mkdir(parents=True, exist_ok=True)
    staging = archive.parent / f".{archive.stem}-package"
    if staging.exists():
        import shutil
        shutil.rmtree(staging)
    package_project(project, staging)
    with tarfile.open(archive, "w:gz") as tar:
        tar.add(staging, arcname=archive.stem)
    import shutil
    shutil.rmtree(staging)
    return archive
