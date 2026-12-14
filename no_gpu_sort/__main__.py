"""no-gpu-sort [FOLDER | IMAGE]: sort a folder's images with the keyboard."""
from __future__ import annotations

import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args and args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    target = Path(args[0]).expanduser().resolve() if args else Path.cwd()
    if target.is_file():
        folder, start_at = target.parent, target.name
    elif target.is_dir():
        folder, start_at = target, None
    else:
        print(f"no-gpu-sort: {target} does not exist", file=sys.stderr)
        return 2

    from .app import run  # GTK import only once arguments are valid
    return run(folder, start_at)


if __name__ == "__main__":
    sys.exit(main())
