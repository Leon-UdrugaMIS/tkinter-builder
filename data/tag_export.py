"""Import/export helpers for Tag Database definitions."""

from __future__ import annotations

import json
from pathlib import Path
from data.tag_database import Tag, TagDatabase


def export_tags(database: TagDatabase, path: str | Path) -> Path:
    target = Path(path)
    definitions = []
    for tag in database.list_tags():
        definitions.append({
            "tag_id": tag.tag_id,
            "display_name": tag.display_name,
            "data_type": tag.data_type,
            "description": tag.description,
            "unit": tag.unit,
            "default_value": tag.default_value,
            "minimum": tag.minimum,
            "maximum": tag.maximum,
            "access": tag.access,
            "source": tag.source,
            "quality": tag.quality,
            "enabled": tag.enabled,
            "archived": tag.archived,
        })
    target.write_text(json.dumps(definitions, indent=2), encoding="utf-8")
    return target


def import_tags(database: TagDatabase, path: str | Path) -> int:
    source = Path(path)
    definitions = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(definitions, list):
        raise ValueError("Tag import must contain a JSON list")
    for definition in definitions:
        if not isinstance(definition, dict):
            raise ValueError("Each tag definition must be a JSON object")
        tag = Tag(
            tag_id=definition["tag_id"],
            display_name=definition.get("display_name", ""),
            data_type=definition.get("data_type", "float"),
            description=definition.get("description", ""),
            unit=definition.get("unit", ""),
            default_value=definition.get("default_value"),
            minimum=definition.get("minimum"),
            maximum=definition.get("maximum"),
            access=definition.get("access", "READ_WRITE"),
            source=definition.get("source", "manual"),
            quality=definition.get("quality", "GOOD"),
            enabled=definition.get("enabled", True),
            archived=definition.get("archived", False),
            value=definition.get("default_value"),
        )
        database.define(tag)
    return len(definitions)
