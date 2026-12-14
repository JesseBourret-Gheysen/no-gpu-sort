"""The sort-folder dialog: asked on first open in a folder, and again with F2."""
from __future__ import annotations

import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk  # noqa: E402

from .core import SortSession  # noqa: E402
from .settings import KEY_LABELS, KEYS  # noqa: E402


def edit_sort_folders(parent: Gtk.Window, session: SortSession, first_time: bool) -> bool:
    """Show the dialog; on OK, save the bindings into `session`. Returns True if saved."""
    current = session.bindings
    if current:
        names = [current.get(k, "") for k in KEYS]
        count = max(i + 1 for i, k in enumerate(KEYS) if k in current)
    else:
        suggested = session.suggested_folders()[:len(KEYS)]
        names = suggested + [""] * (len(KEYS) - len(suggested))
        count = len(suggested) or 2

    dlg = Gtk.Dialog(title="Sort folders" if not first_time else "New folder: set up sorting",
                     transient_for=parent, modal=True)
    dlg.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Save", Gtk.ResponseType.OK)
    dlg.set_default_response(Gtk.ResponseType.OK)
    box = dlg.get_content_area()
    box.set_border_width(12)
    box.set_spacing(8)

    row = Gtk.Box(spacing=8)
    row.pack_start(Gtk.Label(label="How many sort folders?"), False, False, 0)
    spin = Gtk.SpinButton.new_with_range(1, len(KEYS), 1)
    spin.set_value(count)
    row.pack_start(spin, False, False, 0)
    box.pack_start(row, False, False, 0)

    grid = Gtk.Grid(column_spacing=8, row_spacing=4)
    entries: list[Gtk.Entry] = []
    widgets: list[tuple[Gtk.Widget, Gtk.Widget]] = []
    for i, key in enumerate(KEYS):
        lbl = Gtk.Label(label=KEY_LABELS[key], width_chars=3)
        ent = Gtk.Entry(text=names[i], width_chars=36, activates_default=True,
                        placeholder_text="subfolder name or /absolute/path")
        grid.attach(lbl, 0, i, 1, 1)
        grid.attach(ent, 1, i, 1, 1)
        entries.append(ent)
        widgets.append((lbl, ent))
    box.pack_start(grid, False, False, 0)

    hint = Gtk.Label(label="Space twice moves an image to ./delete-me/", xalign=0)
    hint.get_style_context().add_class("dim-label")
    box.pack_start(hint, False, False, 0)
    error = Gtk.Label(xalign=0)
    error.get_style_context().add_class("error")
    box.pack_start(error, False, False, 0)

    def show_rows(*_):
        n = spin.get_value_as_int()
        for i, (lbl, ent) in enumerate(widgets):
            lbl.set_visible(i < n)
            ent.set_visible(i < n)
    spin.connect("value-changed", show_rows)
    box.show_all()
    show_rows()
    entries[0].grab_focus()

    saved = False
    while dlg.run() == Gtk.ResponseType.OK:
        n = spin.get_value_as_int()
        bindings = {k: entries[i].get_text() for i, k in enumerate(KEYS[:n])}
        try:
            session.set_bindings(bindings)
        except ValueError as e:
            error.set_text(str(e))
            continue
        saved = True
        break
    dlg.destroy()
    return saved
