#!/usr/bin/env bash
# Install no-gpu-sort for the current user (no sudo needed).
#   - app code + its own venv in ~/.local/share/no-gpu-sort
#   - launcher ~/.local/bin/no-gpu-sort
#   - "Open With" entry, and a Thunar right-click action
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/no-gpu-sort"
BIN="$HOME/.local/bin/no-gpu-sort"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
UCA="${XDG_CONFIG_HOME:-$HOME/.config}/Thunar/uca.xml"

python3 -c 'import gi; gi.require_version("Gtk", "3.0")' 2>/dev/null || {
  echo "Needs PyGObject + GTK3:  sudo apt install python3-gi gir1.2-gtk-3.0" >&2; exit 1; }

echo "→ copying app to $DEST"
mkdir -p "$DEST"
rm -rf "$DEST/no_gpu_sort"
cp -r "$SRC/no_gpu_sort" "$DEST/"
find "$DEST/no_gpu_sort" -name __pycache__ -prune -exec rm -rf {} +

echo "→ venv with Pillow (EXIF, WebP/HEIC/AVIF fallback)"
if [ ! -x "$DEST/venv/bin/python" ]; then
  python3 -m venv --system-site-packages "$DEST/venv"
fi
"$DEST/venv/bin/pip" install --quiet --upgrade Pillow pillow-heif \
  || echo "  (pip failed: app still runs; metadata and WebP/HEIC support will be limited)"

echo "→ launcher $BIN"
mkdir -p "$(dirname "$BIN")"
cat > "$BIN" <<LAUNCH
#!/bin/sh
PYTHONPATH="$DEST" exec "$DEST/venv/bin/python" -m no_gpu_sort "\$@"
LAUNCH
chmod +x "$BIN"

echo "→ Open With entry"
mkdir -p "$APPS"
sed "s|@BIN@|$BIN|" "$SRC/data/no-gpu-sort.desktop" > "$APPS/no-gpu-sort.desktop"
command -v update-desktop-database >/dev/null && update-desktop-database "$APPS" 2>/dev/null || true

echo "→ Thunar right-click action"
mkdir -p "$(dirname "$UCA")"
[ -f "$UCA" ] || printf '<?xml version="1.0" encoding="UTF-8"?>\n<actions>\n</actions>\n' > "$UCA"
cp "$UCA" "$UCA.bak-no-gpu-sort"
ACTION="$(sed "s|@BIN@|$BIN|" "$SRC/data/thunar-action.xml")" python3 - "$UCA" <<'PY'
import os, re, sys
path = sys.argv[1]
xml = open(path, encoding="utf-8").read()
# drop an older copy of our action, then add the current one
xml = re.sub(r"<action>(?:(?!</action>).)*?<unique-id>no-gpu-sort-action</unique-id>.*?</action>\n?",
             "", xml, flags=re.S)
xml = xml.replace("</actions>", os.environ["ACTION"] + "\n</actions>", 1)
open(path, "w", encoding="utf-8").write(xml)
PY

echo
echo "Done. Right-click a folder or image in Thunar → 'Sort images here (no-gpu-sort)'."
echo "If the menu item is missing, restart Thunar:  thunar -q"
