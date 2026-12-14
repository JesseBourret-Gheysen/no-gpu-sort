"""SortSession: everything the app does to files, with no GUI code."""
from __future__ import annotations

import shutil
from pathlib import Path

from . import media, settings

DELETE_FOLDER = "delete-me"


class SortSession:
    def __init__(self, folder: Path, start_at: str | None = None):
        self.folder = Path(folder)
        self.images = self._scan()
        self._settings = settings.load(self.folder)
        self.index = 0
        self._undo: list[tuple[Path, Path]] = []  # (moved-to, came-from)
        target = start_at or (self._settings and self._settings.last_image)
        if target:
            self._go_to_name(target)

    # -- listing -----------------------------------------------------------
    def _scan(self) -> list[Path]:
        found = [p for p in self.folder.iterdir()
                 if p.is_file() and not p.name.startswith(".") and media.is_image(p)]
        return sorted(found, key=lambda p: media.natural_key(p.name))

    def _go_to_name(self, name: str) -> None:
        for i, p in enumerate(self.images):
            if p.name == name:
                self.index = i
                return

    @property
    def count(self) -> int:
        return len(self.images)

    @property
    def current(self) -> Path | None:
        return self.images[self.index] if self.images else None

    # -- navigation --------------------------------------------------------
    def next(self) -> None:
        self.index = min(self.index + 1, max(self.count - 1, 0))

    def prev(self) -> None:
        self.index = max(self.index - 1, 0)

    def first(self) -> None:
        self.index = 0

    def last(self) -> None:
        self.index = max(self.count - 1, 0)

    # -- moving files ------------------------------------------------------
    def target_folder(self, key: str) -> Path | None:
        name = self.bindings.get(key)
        return self._resolve(name) if name else None

    def _resolve(self, name: str) -> Path:
        path = Path(name).expanduser()
        return path if path.is_absolute() else self.folder / path

    def suggested_folders(self) -> list[str]:
        """Existing visible subfolders, to pre-fill the setup dialog."""
        subs = [p.name for p in self.folder.iterdir()
                if p.is_dir() and not p.name.startswith(".") and p.name != DELETE_FOLDER]
        return sorted(subs, key=media.natural_key)

    def sort(self, key: str) -> Path | None:
        """Move the current image into the folder bound to `key`.

        Returns where it went, or None if nothing moved."""
        target = self.target_folder(key)
        if target is None:
            return None
        return self._move_current(target)

    def delete(self) -> Path | None:
        """Move the current image into ./delete-me/ (never the system Trash)."""
        return self._move_current(self.folder / DELETE_FOLDER)

    def undo(self) -> Path | None:
        """Put the most recently moved image back. Returns its restored path."""
        while self._undo:
            moved_to, came_from = self._undo.pop()
            if not moved_to.exists():
                continue
            back = _free_name(came_from)
            shutil.move(str(moved_to), str(back))
            self.images.append(back)
            self.images.sort(key=lambda p: media.natural_key(p.name))
            self.index = self.images.index(back)
            self._save()
            return back
        return None

    def _move_current(self, target: Path) -> Path | None:
        src = self.current
        if src is None:
            return None
        if not src.exists():
            self._drop_current()
            return None
        target.mkdir(parents=True, exist_ok=True)
        dest = _free_name(target / src.name)
        shutil.move(str(src), str(dest))
        self._undo.append((dest, src))
        self._drop_current()
        self._save()
        return dest

    def _drop_current(self) -> None:
        del self.images[self.index]
        self.index = min(self.index, max(self.count - 1, 0))

    # -- settings ----------------------------------------------------------
    @property
    def needs_setup(self) -> bool:
        return self._settings is None

    @property
    def bindings(self) -> dict[str, str]:
        return dict(self._settings.bindings) if self._settings else {}

    def set_bindings(self, bindings: dict[str, str]) -> None:
        for key, name in bindings.items():
            if key not in settings.KEYS:
                raise ValueError(f"{key!r} is not a sort key")
            if not name.strip():
                raise ValueError(f"folder for {key!r} is empty")
            if self._resolve(name.strip()) == self.folder / DELETE_FOLDER:
                raise ValueError(f"{DELETE_FOLDER!r} is reserved for deletions")
            if self._resolve(name.strip()).resolve() == self.folder.resolve():
                raise ValueError("a sort folder can't be the folder being sorted")
        bindings = {k: v.strip() for k, v in bindings.items()}
        seen: set[Path] = set()
        for name in bindings.values():
            resolved = self._resolve(name)
            if resolved in seen:
                raise ValueError(f"two keys point at the same folder: {name}")
            seen.add(resolved)
        self._settings = settings.Settings(bindings=dict(bindings))
        self._save()

    def _save(self) -> None:
        if self._settings is None:
            return
        self._settings.last_image = self.current.name if self.current else None
        settings.save(self.folder, self._settings)

    def close(self) -> None:
        self._save()


def _free_name(path: Path) -> Path:
    """`path`, or `stem (n).ext` with the lowest n that does not exist yet."""
    if not path.exists():
        return path
    n = 1
    while True:
        candidate = path.with_name(f"{path.stem} ({n}){path.suffix}")
        if not candidate.exists():
            return candidate
        n += 1
