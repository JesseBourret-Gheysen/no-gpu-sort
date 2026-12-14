# no-gpu-sort

A tiny Linux image sorter: one image at a time, one keystroke to file it. It uses GTK3 drawn on the CPU (no GPU needed), and opens in about a third of a second.

Right-click any folder (or any image) in Thunar → **Sort images here**. The app shows every image directly in that folder (not subfolders), with metadata on the right.

## Keys

| Key | Action |
|-----|--------|
| ← → ↑ ↓ A D S W | Move the image into the sort folder bound to that key |
| Space, Space | Move the image into `./delete-me/` (any other key after the first Space cancels) |
| Ctrl+Z | Undo the last move or delete (repeatable) |
| PgDn / PgUp / mouse wheel | Next / previous image without sorting |
| Home / End | First / last image |
| I | Show/hide the metadata panel |
| F2 | Edit the sort folders |
| Esc / Q | Quit |

## Per-folder setup

The first time you open a folder, the app asks **How many sort folders?** (1–8) and a name for each. Keys are given out in the order ← → ↑ ↓ A D S W. Existing subfolders are offered as names. A name is a subfolder (created when first used); an absolute path such as `/mnt/other/keepers` also works.

The answers are saved in `.no-gpu-sort.json` in that folder, together with the last image you viewed. Opening the folder again reuses them and resumes where you stopped. Change them with **F2**.

Nothing is ever erased: "deleted" images go to `delete-me/` on the same drive, so they don't fill your home drive's Trash. Empty it yourself when you're sure ([ADR 0002](docs/adr/0002-delete-me-folder-not-trash.md)).

## Formats

Anything GdkPixbuf reads (JPEG, PNG, GIF, BMP, TIFF, SVG, ICO, …), plus WebP, HEIC/HEIF and AVIF through Pillow. Animated GIF/WebP play. JPEG EXIF orientation is applied. Video is not supported.

## Install

Needs Python 3.10+, PyGObject and GTK3, which come with a Debian/Ubuntu/XFCE desktop (`sudo apt install python3-gi gir1.2-gtk-3.0` if missing).

```bash
git clone https://github.com/JesseBourret-Gheysen/no-gpu-sort
cd no-gpu-sort
./install.sh        # no sudo; installs into ~/.local
```

This adds:
- the app plus a venv with Pillow, in `~/.local/share/no-gpu-sort`
- the `~/.local/bin/no-gpu-sort` launcher
- an "Open With" desktop entry
- a Thunar custom action (`~/.config/Thunar/uca.xml`; a backup is saved as `uca.xml.bak-no-gpu-sort`)

Run `thunar -q` if the menu item doesn't show up right away. `./uninstall.sh` removes everything.

From a terminal: `no-gpu-sort [FOLDER | IMAGE]`.

Other file managers: use "Open With → no-gpu-sort", or add a custom action that runs `~/.local/bin/no-gpu-sort %f`.

## Development

```bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install pytest Pillow pillow-heif
.venv/bin/python -m pytest
```

`no_gpu_sort/core.py` (`SortSession`) holds all file behaviour and is test-driven. `app.py`, `dialogs.py` and `decode.py` are the thin GTK layer. Vocabulary is in [GLOSSARY.md](GLOSSARY.md); decisions are in [docs/adr](docs/adr).
