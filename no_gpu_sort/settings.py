"""Per-folder settings: the hidden .no-gpu-sort.json file in each sorted folder."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

FILENAME = ".no-gpu-sort.json"
VERSION = 1

# Sort keys, in the order they are handed out (GDK key names).
KEYS = ["Left", "Right", "Up", "Down", "a", "d", "s", "w"]
KEY_LABELS = {"Left": "←", "Right": "→", "Up": "↑", "Down": "↓",
              "a": "A", "d": "D", "s": "S", "w": "W"}


@dataclass
class Settings:
    bindings: dict[str, str] = field(default_factory=dict)
    last_image: str | None = None


def load(folder: Path) -> Settings | None:
    """Settings for `folder`, or None when the folder has never been set up."""
    path = Path(folder) / FILENAME
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        bindings = {k: str(v) for k, v in data["bindings"].items() if k in KEYS and str(v).strip()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    if not bindings:
        return None
    last = data.get("last_image")
    return Settings(bindings=bindings, last_image=last if isinstance(last, str) else None)


def save(folder: Path, s: Settings) -> None:
    """Write atomically so a crash never leaves a half-written file."""
    path = Path(folder) / FILENAME
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps({"version": VERSION, "bindings": s.bindings,
                               "last_image": s.last_image}, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def bindings_for(names: list[str]) -> dict[str, str]:
    """Bind folder names to the first len(names) keys, in KEYS order."""
    if not 1 <= len(names) <= len(KEYS):
        raise ValueError(f"need 1-{len(KEYS)} sort folders, got {len(names)}")
    return dict(zip(KEYS, names))
