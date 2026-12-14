"""Turn an image file into something GTK can paint, off the main thread.

GdkPixbuf is tried first (fast, scales JPEG while decoding). Formats it has no
loader for (WebP, HEIC, AVIF, JXL on a stock system) fall back to Pillow.
Static images are decoded no larger than the screen, so memory stays small.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf, GLib  # noqa: E402

from . import media  # noqa: E402

ANIMATED_EXTS = {"gif", "webp", "apng", "png"}
MAX_FRAMES = 500


@dataclass
class Decoded:
    path: Path
    pixbuf: GdkPixbuf.Pixbuf | None = None            # static image
    animation: GdkPixbuf.PixbufAnimation | None = None  # native animation
    frames: list[tuple[GdkPixbuf.Pixbuf, int]] = field(default_factory=list)  # Pillow animation
    metadata: list[tuple[str, str]] = field(default_factory=list)
    error: str | None = None


def decode(path: Path, max_side: int) -> Decoded:
    out = Decoded(path)
    try:
        _decode_gdk(path, max_side, out)
    except Exception:  # noqa: BLE001 - no loader / corrupt: try Pillow next
        try:
            _decode_pillow(path, max_side, out)
        except Exception as e:  # noqa: BLE001
            out.error = f"Can't display this file ({type(e).__name__}: {e})"
    out.metadata = media.read_metadata(path)
    return out


def _decode_gdk(path: Path, max_side: int, out: Decoded) -> None:
    if path.suffix[1:].lower() in ANIMATED_EXTS:
        anim = GdkPixbuf.PixbufAnimation.new_from_file(str(path))
        if not anim.is_static_image():
            out.animation = anim
            return
    info = GdkPixbuf.Pixbuf.get_file_info(str(path))
    if info is None or info[0] is None:
        raise GLib.Error("no GdkPixbuf loader")
    _fmt, w, h = info
    if max(w, h) > max_side:
        pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(str(path), max_side, max_side, True)
    else:
        pb = GdkPixbuf.Pixbuf.new_from_file(str(path))
    out.pixbuf = pb.apply_embedded_orientation() or pb


def _decode_pillow(path: Path, max_side: int, out: Decoded) -> None:
    from PIL import Image, ImageOps

    media._register_heif()
    with Image.open(path) as im:
        n = getattr(im, "n_frames", 1)
        if n > 1:
            for i in range(min(n, MAX_FRAMES)):
                im.seek(i)
                frame = im.convert("RGBA")
                frame.thumbnail((max_side, max_side))
                out.frames.append((_to_pixbuf(frame), int(im.info.get("duration", 100)) or 100))
            return
        im = ImageOps.exif_transpose(im)
        im.thumbnail((max_side, max_side))
        out.pixbuf = _to_pixbuf(im.convert("RGBA" if "A" in im.getbands() else "RGB"))


def _to_pixbuf(im) -> GdkPixbuf.Pixbuf:
    has_alpha = im.mode == "RGBA"
    channels = 4 if has_alpha else 3
    data = GLib.Bytes.new(im.tobytes())
    return GdkPixbuf.Pixbuf.new_from_bytes(data, GdkPixbuf.Colorspace.RGB, has_alpha, 8,
                                           im.width, im.height, im.width * channels)
