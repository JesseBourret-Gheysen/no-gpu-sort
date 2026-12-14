"""What counts as an image, and how image names are ordered."""
from __future__ import annotations

import re
from pathlib import Path

IMAGE_EXTENSIONS = frozenset({
    "jpg", "jpeg", "jpe", "jfif", "png", "apng", "gif", "bmp", "dib", "webp",
    "tif", "tiff", "ico", "icns", "cur", "svg", "svgz", "heic", "heif", "avif",
    "jxl", "pnm", "ppm", "pgm", "pbm", "pam", "tga", "xpm", "xbm", "qtif",
})

_DIGITS = re.compile(r"(\d+)")


def is_image(path: Path) -> bool:
    return path.suffix[1:].lower() in IMAGE_EXTENSIONS


def natural_key(name: str) -> list:
    """Sort key so that img2 comes before img10 (case-insensitive)."""
    return [(0, int(part), "") if part.isdigit() else (1, 0, part.casefold())
            for part in _DIGITS.split(name)]


def human_size(n: int) -> str:
    for unit in ("B", "KiB", "MiB", "GiB"):
        if n < 1024 or unit == "GiB":
            return f"{n} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return str(n)


def read_metadata(path: Path) -> list[tuple[str, str]]:
    """File facts plus every EXIF tag Pillow can read, as (label, value) rows.

    Never raises for a bad image: unreadable parts are just left out."""
    import datetime

    rows: list[tuple[str, str]] = [("Name", path.name)]
    try:
        st = path.stat()
        rows.append(("Size", human_size(st.st_size)))
        rows.append(("Modified", datetime.datetime.fromtimestamp(st.st_mtime)
                     .strftime("%Y-%m-%d %H:%M:%S")))
    except OSError:
        return rows
    try:
        rows += _pillow_rows(path)
    except Exception:  # noqa: BLE001 - any decoder error just means "no extra metadata"
        pass
    return rows


def _pillow_rows(path: Path) -> list[tuple[str, str]]:
    from PIL import ExifTags, Image
    _register_heif()

    rows: list[tuple[str, str]] = []
    with Image.open(path) as im:
        rows.append(("Dimensions", f"{im.width} × {im.height}"))
        rows.append(("Format", im.format or "?"))
        rows.append(("Mode", im.mode))
        frames = getattr(im, "n_frames", 1)
        if frames > 1:
            rows.append(("Frames", str(frames)))
        exif = im.getexif()
        # Main IFD first (camera, date), then the Exif and GPS sub-IFDs.
        for k, v in exif.items():
            if k not in (ExifTags.IFD.Exif, ExifTags.IFD.GPSInfo):
                rows.append((ExifTags.TAGS.get(k, hex(k)), _fmt(v)))
        for ifd_id, names, prefix in ((ExifTags.IFD.Exif, ExifTags.TAGS, ""),
                                      (ExifTags.IFD.GPSInfo, ExifTags.GPSTAGS, "GPS ")):
            try:
                sub = exif.get_ifd(ifd_id)
            except Exception:  # noqa: BLE001
                continue
            for k, v in sub.items():
                rows.append((prefix + names.get(k, hex(k)), _fmt(v)))
    return rows


def _fmt(v) -> str:
    if isinstance(v, bytes):
        text = v.rstrip(b"\0")
        if len(text) > 64:
            return f"<{len(v)} bytes>"
        try:
            return text.decode("utf-8")
        except UnicodeDecodeError:
            return text.hex()
    if isinstance(v, tuple):
        return ", ".join(_fmt(x) for x in v)
    if isinstance(v, float):
        return f"{v:g}"
    return str(v).strip("\0 ")


_heif_done = False


def _register_heif() -> None:
    """Let Pillow open HEIC/AVIF when pillow-heif is installed (optional)."""
    global _heif_done
    if _heif_done:
        return
    _heif_done = True
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
        if hasattr(pillow_heif, "register_avif_opener"):
            pillow_heif.register_avif_opener()
    except Exception:  # noqa: BLE001
        pass
