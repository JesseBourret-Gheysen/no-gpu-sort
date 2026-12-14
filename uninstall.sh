#!/usr/bin/env bash
# Remove no-gpu-sort. Per-folder .no-gpu-sort.json files are left alone.
set -euo pipefail
DEST="${XDG_DATA_HOME:-$HOME/.local/share}/no-gpu-sort"
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
UCA="${XDG_CONFIG_HOME:-$HOME/.config}/Thunar/uca.xml"
rm -rf "$DEST" "$HOME/.local/bin/no-gpu-sort" "$APPS/no-gpu-sort.desktop"
if [ -f "$UCA" ]; then
  python3 - "$UCA" <<'PY'
import re, sys
p = sys.argv[1]
xml = open(p, encoding="utf-8").read()
xml = re.sub(r"<action>(?:(?!</action>).)*?<unique-id>no-gpu-sort-action</unique-id>.*?</action>\n?",
             "", xml, flags=re.S)
open(p, "w", encoding="utf-8").write(xml)
PY
fi
echo "no-gpu-sort removed."
