"""Project manifest metadata."""

from dataclasses import asdict, dataclass
from pathlib import Path
import json


@dataclass
class ProjectManifest:
    name: str
    version: str = "4.6"
    entry_screen: str = "Main Screen"
    runtime_profile: str = "operator"

    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "ProjectManifest":
        return cls(**json.loads(Path(path).read_text(encoding="utf-8")))
