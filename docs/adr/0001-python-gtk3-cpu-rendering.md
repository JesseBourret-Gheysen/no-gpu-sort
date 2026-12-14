# ADR 0001: Python + GTK3, CPU rendering

## Status
Accepted (2026-12-14)

## Context
The app must start fast, stay light, run on a machine with no reliable GPU path ("no-gpu"), and integrate with XFCE/Thunar. PyGObject and GTK3 are already installed on Debian/XFCE; GTK4, Qt and Electron are not, and GTK4 renders through the GPU (GL/Vulkan) by default.

## Decision
Python 3 + PyGObject + GTK3. Images are drawn with Cairo (CPU). Decoding happens on a 2-thread pool with GdkPixbuf, falling back to Pillow (+ pillow-heif) for formats with no pixbuf loader. Static images are decoded no larger than the screen.

## Consequences
- Cold start is ~0.35 s to the first image, and no build step is needed.
- Pillow lives in the app's own venv (`--system-site-packages` for `gi`), so installing needs no sudo.
- All file logic lives in `core.SortSession`, which has no GTK code and is unit-tested; the GTK layer is thin and checked by hand.
