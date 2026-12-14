"""The window: one image, a metadata panel, a status line. Keys go to SortSession."""
from __future__ import annotations

import os
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk  # noqa: E402

from . import dialogs  # noqa: E402
from .core import DELETE_FOLDER, SortSession  # noqa: E402
from .decode import Decoded, decode  # noqa: E402
from .settings import KEY_LABELS, KEYS  # noqa: E402

CACHE_SIZE = 6

CSS = b"""
#status { background: #1b1b1b; color: #ccc; padding: 4px 10px; }
#confirm { background: #a01818; color: white; padding: 10px 18px; font-weight: bold; font-size: 15px; }
#meta { background: #181818; }
#meta treeview { background: #181818; color: #ddd; }
"""


class SorterWindow(Gtk.Window):
    def __init__(self, session: SortSession):
        super().__init__(title="no-gpu-sort")
        self.session = session
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.cache: OrderedDict[Path, object] = OrderedDict()  # Path -> Future[Decoded]
        self.shown: Decoded | None = None
        self.anim_iter = None
        self.anim_frame = 0
        self.anim_timer = 0
        self.scaled_key = None
        self.scaled: GdkPixbuf.Pixbuf | None = None
        self.pending_delete = False
        self.message = ""

        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider,
                                                 Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", True)

        geo = Gdk.Display.get_default().get_monitor(0).get_geometry()
        scale = self.get_scale_factor()
        self.max_side = max(geo.width, geo.height) * scale

        self.view = Gtk.DrawingArea(name="view", hexpand=True, vexpand=True)
        self.view.connect("draw", self.on_draw)
        self.view.add_events(Gdk.EventMask.SCROLL_MASK | Gdk.EventMask.SMOOTH_SCROLL_MASK)
        self.view.connect("scroll-event", self.on_scroll)

        self.confirm = Gtk.Label(name="confirm", halign=Gtk.Align.CENTER,
                                 valign=Gtk.Align.CENTER, no_show_all=True,
                                 label="Delete?  Space = move to delete-me/   ·   any other key = cancel")
        overlay = Gtk.Overlay()
        overlay.add(self.view)
        overlay.add_overlay(self.confirm)

        self.status = Gtk.Label(name="status", xalign=0, ellipsize=3, use_markup=True)
        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        left.pack_start(overlay, True, True, 0)
        left.pack_start(self.status, False, False, 0)

        self.meta_store = Gtk.ListStore(str, str)
        tree = Gtk.TreeView(model=self.meta_store, headers_visible=False,
                            can_focus=False, enable_search=False)
        for i, (width, weight) in enumerate(((130, 600), (-1, 400))):
            cell = Gtk.CellRendererText(ellipsize=3 if i == 0 else 0, weight=weight,
                                        wrap_mode=2, wrap_width=220 if i else -1)
            col = Gtk.TreeViewColumn("", cell, text=i)
            if width > 0:
                col.set_fixed_width(width)
                col.set_sizing(Gtk.TreeViewColumnSizing.FIXED)
            tree.append_column(col)
        self.meta_panel = Gtk.ScrolledWindow(name="meta", can_focus=False,
                                             hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.meta_panel.set_size_request(380, -1)
        self.meta_panel.add(tree)

        root = Gtk.Box()
        root.pack_start(left, True, True, 0)
        root.pack_start(self.meta_panel, False, False, 0)
        self.add(root)

        self.set_default_size(1400, 900)
        self.maximize()
        self.connect("key-press-event", self.on_key)
        self.connect("delete-event", self.on_quit)
        self.show_all()
        self.show_current()

    # -- image pipeline ----------------------------------------------------
    def request(self, path: Path):
        fut = self.cache.get(path)
        if fut is None:
            fut = self.pool.submit(decode, path, self.max_side)
            self.cache[path] = fut
            while len(self.cache) > CACHE_SIZE:
                self.cache.popitem(last=False)
        else:
            self.cache.move_to_end(path)
        return fut

    def show_current(self):
        self.stop_animation()
        self.scaled_key = None
        path = self.session.current
        self.shown = None
        self.update_status()
        if path is None:
            self.meta_store.clear()
            self.view.queue_draw()
            return
        fut = self.request(path)
        fut.add_done_callback(lambda f, p=path: GLib.idle_add(self.on_decoded, p, f))
        # Preload neighbours so the next keystroke shows instantly.
        i, imgs = self.session.index, self.session.images
        for j in (i + 1, i + 2, i - 1):
            if 0 <= j < len(imgs):
                self.request(imgs[j])

    def on_decoded(self, path: Path, fut):
        if path != self.session.current:
            return False
        try:
            self.shown = fut.result()
        except Exception as e:  # noqa: BLE001
            self.shown = Decoded(path, error=str(e))
        self.meta_store.clear()
        for k, v in self.shown.metadata:
            self.meta_store.append([k, v])
        if self.shown.animation is not None:
            self.anim_iter = self.shown.animation.get_iter(None)
            self.schedule_frame(self.anim_iter.get_delay_time())
        elif self.shown.frames:
            self.anim_frame = 0
            self.schedule_frame(self.shown.frames[0][1])
        self.view.queue_draw()
        return False

    def schedule_frame(self, delay_ms: int):
        if delay_ms is not None and delay_ms >= 0:
            self.anim_timer = GLib.timeout_add(max(delay_ms, 20), self.next_frame)

    def next_frame(self):
        self.anim_timer = 0
        if self.shown is None:
            return False
        if self.anim_iter is not None:
            self.anim_iter.advance(None)
            self.schedule_frame(self.anim_iter.get_delay_time())
        elif self.shown.frames:
            self.anim_frame = (self.anim_frame + 1) % len(self.shown.frames)
            self.schedule_frame(self.shown.frames[self.anim_frame][1])
        self.view.queue_draw()
        return False

    def stop_animation(self):
        if self.anim_timer:
            GLib.source_remove(self.anim_timer)
            self.anim_timer = 0
        self.anim_iter = None

    def current_pixbuf(self):
        d = self.shown
        if d is None:
            return None
        if self.anim_iter is not None:
            return self.anim_iter.get_pixbuf()
        if d.frames:
            return d.frames[self.anim_frame][0]
        return d.pixbuf

    def on_draw(self, widget, cr):
        w, h = widget.get_allocated_width(), widget.get_allocated_height()
        cr.set_source_rgb(0.067, 0.067, 0.067)
        cr.paint()
        pb = self.current_pixbuf()
        if pb is None:
            text = None
            if self.session.current is None:
                text = "No images in this folder"
            elif self.shown is not None and self.shown.error:
                text = self.shown.error
            if text:
                cr.set_source_rgb(0.7, 0.7, 0.7)
                cr.set_font_size(18)
                ext = cr.text_extents(text)
                cr.move_to((w - ext.width) / 2, h / 2)
                cr.show_text(text)
            return False
        pw, ph = pb.get_width(), pb.get_height()
        s = min(w / pw, h / ph, 4.0)
        tw, th = max(1, int(pw * s)), max(1, int(ph * s))
        if self.anim_iter is None and not self.shown.frames:
            key = (id(pb), tw, th)
            if self.scaled_key != key:
                self.scaled = pb if (tw, th) == (pw, ph) else pb.scale_simple(
                    tw, th, GdkPixbuf.InterpType.BILINEAR)
                self.scaled_key = key
            pb = self.scaled
        else:
            pb = pb.scale_simple(tw, th, GdkPixbuf.InterpType.BILINEAR)
        Gdk.cairo_set_source_pixbuf(cr, pb, (w - tw) // 2, (h - th) // 2)
        cr.paint()
        return False

    # -- status line -------------------------------------------------------
    def update_status(self):
        s = self.session
        esc = GLib.markup_escape_text
        pos = f"<b>{s.index + 1 if s.count else 0} / {s.count}</b>"
        name = esc(s.current.name) if s.current else ""
        if s.bindings:
            legend = "   ".join(f"<b>{KEY_LABELS[k]}</b> {esc(v)}"
                                for k, v in s.bindings.items())
        else:
            legend = "<b>F2</b> set sort folders"
        tail = ("   ·   <b>Space</b> delete   <b>Ctrl+Z</b> undo   <b>PgUp/PgDn</b> browse"
                "   <b>I</b> info   <b>F2</b> settings")
        msg = f"   ·   {self.message}" if self.message else ""
        self.status.set_markup(f"{pos}  {name}{msg}\n{legend}{tail}")

    def say(self, text: str, error: bool = False):
        esc = GLib.markup_escape_text(text)
        self.message = f"<span foreground='#ff6b6b'>{esc}</span>" if error else esc
        self.update_status()

    # -- input -------------------------------------------------------------
    def on_key(self, _w, event):
        keyval = Gdk.keyval_to_lower(event.keyval)
        name = Gdk.keyval_name(keyval) or ""
        ctrl = bool(event.state & Gdk.ModifierType.CONTROL_MASK)

        if self.pending_delete:
            self.pending_delete = False
            self.confirm.hide()
            if name == "space":
                self.act(self.session.delete, f"→ {DELETE_FOLDER}/")
            else:
                self.say("Delete cancelled")
            return True

        if ctrl and name == "z":
            self.act(self.session.undo, "↶ restored")
        elif ctrl or event.state & Gdk.ModifierType.MOD1_MASK:
            return False
        elif name == "space":
            if self.session.current is not None:
                self.pending_delete = True
                self.confirm.show()
        elif name in KEYS:
            if name in self.session.bindings:
                self.act(lambda: self.session.sort(name), f"→ {self.session.bindings[name]}/")
            elif self.session.needs_setup:
                self.open_settings(False)
        elif name in ("Page_Down", "Next", "KP_Next", "j"):
            self.go(self.session.next)
        elif name in ("Page_Up", "Prior", "KP_Prior", "k"):
            self.go(self.session.prev)
        elif name == "Home":
            self.go(self.session.first)
        elif name == "End":
            self.go(self.session.last)
        elif name == "i":
            self.meta_panel.set_visible(not self.meta_panel.get_visible())
        elif name == "F2":
            self.open_settings(False)
        elif name in ("Escape", "q"):
            self.on_quit()
        else:
            return False
        return True

    def on_scroll(self, _w, event):
        ok, _dx, dy = event.get_scroll_deltas()
        if event.direction == Gdk.ScrollDirection.DOWN or (ok and dy > 0):
            self.go(self.session.next)
        elif event.direction == Gdk.ScrollDirection.UP or (ok and dy < 0):
            self.go(self.session.prev)
        return True

    def go(self, move):
        before = self.session.current
        move()
        self.message = ""
        if self.session.current != before:
            self.show_current()

    def act(self, action, label: str):
        name = self.session.current.name if self.session.current else ""
        try:
            result = action()
        except OSError as e:
            self.say(f"Failed: {e}", error=True)
            return
        if result is None:
            self.say("Nothing to undo" if "restored" in label else
                     f"{name} is gone (moved outside the app?) — skipped")
        else:
            self.message = GLib.markup_escape_text(
                f"{label} {result.name}" if "restored" in label else f"{name} {label}")
        self.show_current()

    def open_settings(self, first_time: bool):
        if dialogs.edit_sort_folders(self, self.session, first_time):
            self.say("Sort folders saved")
        else:
            self.update_status()

    def on_quit(self, *_):
        try:
            self.session.close()
        except OSError:
            pass
        self.pool.shutdown(wait=False, cancel_futures=True)
        Gtk.main_quit()
        return False


def run(folder: Path, start_at: str | None) -> int:
    session = SortSession(folder, start_at=start_at)
    win = SorterWindow(session)
    if session.needs_setup:
        GLib.idle_add(lambda: (win.open_settings(True), False)[1])
    if os.environ.get("NO_GPU_SORT_QUIT_AFTER_LOAD"):
        GLib.timeout_add(50, _quit_when_shown, win)
    Gtk.main()
    return 0


def _quit_when_shown(win: SorterWindow):
    if win.shown is not None or win.session.current is None:
        win.on_quit()
        return False
    return True
