#!/usr/bin/python3
"""Settings tool for kde-snap-overlay-dp2 (Phase 5).

Edits the layoutsJson kwinrc setting (the single source of truth) and
reconfigures KWin. Validation mirrors parseLayoutsJson in main.js.
Run with system python3 (Gtk4): /usr/bin/python3 snap-overlay-settings.py
"""

import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from snap_overlay_layouts import build_layouts_json, parse_layouts_json, validate_layouts, ZONE_IDS

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio

GROUP = "Script-kde-snap-overlay"
KEY = "layoutsJson"


def read_current():
    try:
        out = subprocess.run(["kreadconfig6", "--file", "kwinrc", "--group", GROUP, "--key", KEY],
                             capture_output=True, text=True, timeout=10)
        text = out.stdout.strip()
        if text:
            layouts, errors = parse_layouts_json(text)
            if not errors:
                return layouts
    except Exception:
        pass
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "layouts.example.json")
    try:
        layouts, errors = parse_layouts_json(open(path).read())
        if not errors:
            return layouts
    except Exception:
        pass
    return [{"id": "all", "name": "All screens", "monitors": ["*"],
             "zones": [{"kind": "quick", "slot": "topLeft"}]}]


def write_and_reconfigure(layouts):
    text = build_layouts_json(layouts)
    subprocess.run(["kwriteconfig6", "--file", "kwinrc", "--group", GROUP, "--key", KEY, text],
                   check=True, timeout=10)
    env = os.environ.copy()
    if "DBUS_SESSION_BUS_ADDRESS" not in env:
        env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path=/run/user/{os.getuid()}/bus"
    subprocess.run(["qdbus6", "org.kde.KWin", "org.kde.KWin.reconfigure"], env=env,
                   capture_output=True, timeout=10)


class ZoneRow(Gtk.Box):
    def __init__(self, zone):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.kind_drop = Gtk.DropDown.new_from_strings(["quick", "rect"])
        self.kind_drop.set_selected(0 if zone.get("kind") == "quick" else 1)
        self.slot_drop = Gtk.DropDown.new_from_strings(ZONE_IDS)
        self.slot_drop.set_selected(ZONE_IDS.index(zone.get("slot", "left")) if zone.get("slot") in ZONE_IDS else 0)
        self.spins = []
        for field in ("x", "y", "w", "h"):
            spin = Gtk.SpinButton.new_with_range(0, 100, 1)
            spin.set_value(zone.get(field, 0))
            self.spins.append(spin)
        self.icon_entry = Gtk.Entry.new()
        self.icon_entry.set_text(zone.get("icon", ""))
        self.icon_entry.set_placeholder_text("icon (optional)")
        self.del_btn = Gtk.Button.new_with_label("Delete zone")
        self.del_btn.connect("clicked", lambda *_: self.get_parent().remove(self))
        for w in (self.kind_drop, self.slot_drop, *self.spins, self.icon_entry, self.del_btn):
            self.append(w)
        self._sync()
        self.kind_drop.connect("notify::selected", lambda *_: self._sync())

    def _sync(self):
        quick = self.kind_drop.get_selected() == 0
        self.slot_drop.set_visible(quick)
        for spin in self.spins:
            spin.set_visible(not quick)

    def to_dict(self):
        zone = {}
        if self.kind_drop.get_selected() == 0:
            zone["kind"] = "quick"
            zone["slot"] = ZONE_IDS[self.slot_drop.get_selected()]
        else:
            zone["kind"] = "rect"
            for field, spin in zip(("x", "y", "w", "h"), self.spins):
                zone[field] = int(spin.get_value())
        icon = self.icon_entry.get_text().strip()
        if icon:
            zone["icon"] = icon
        return zone


class LayoutCard(Gtk.Box):
    def __init__(self, layout):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.append(Gtk.Label.new("Layout"))
        self.id_entry = Gtk.Entry.new()
        self.id_entry.set_text(layout.get("id", ""))
        self.id_entry.set_placeholder_text("id")
        self.name_entry = Gtk.Entry.new()
        self.name_entry.set_text(layout.get("name", ""))
        self.name_entry.set_placeholder_text("name")
        self.monitors_entry = Gtk.Entry.new()
        self.monitors_entry.set_text(", ".join(layout.get("monitors", ["*"])))
        self.monitors_entry.set_placeholder_text("monitors, comma-separated (* = all)")
        self.zones_box = Gtk.Box.new(Gtk.Orientation.VERTICAL, 4)
        for zone in layout.get("zones", []):
            self.zones_box.append(ZoneRow(zone))
        add_zone = Gtk.Button.new_with_label("Add zone")
        add_zone.connect("clicked", lambda *_: self.zones_box.append(ZoneRow({"kind": "quick", "slot": "left"})))
        del_layout = Gtk.Button.new_with_label("Delete layout")
        del_layout.connect("clicked", lambda *_: self.get_parent().remove(self))
        for w in (self.id_entry, self.name_entry, self.monitors_entry, self.zones_box, add_zone, del_layout):
            self.append(w)

    def to_dict(self):
        zones = [row.to_dict() for row in self.zones_box.get_children() if isinstance(row, ZoneRow)]
        return {
            "id": self.id_entry.get_text().strip(),
            "name": self.name_entry.get_text().strip(),
            "monitors": [m.strip() for m in self.monitors_entry.get_text().split(",") if m.strip()],
            "zones": zones,
        }


class Window(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app)
        self.set_title("kde-snap-overlay — Layouts")
        self.set_default_size(640, 700)
        self.layouts_box = Gtk.Box.new(Gtk.Orientation.VERTICAL, 8)
        for layout in read_current():
            self.layouts_box.append(LayoutCard(layout))
        add_layout = Gtk.Button.new_with_label("Add layout")
        add_layout.connect("clicked", lambda *_: self.layouts_box.append(
            LayoutCard({"id": "new", "name": "New", "monitors": ["*"],
                        "zones": [{"kind": "quick", "slot": "left"}]})))
        apply_btn = Gtk.Button.new_with_label("Apply & reconfigure")
        apply_btn.connect("clicked", self.on_apply)
        reset_btn = Gtk.Button.new_with_label("Reset to example")
        reset_btn.connect("clicked", self.on_reset)
        header = Gtk.Box.new(Gtk.Orientation.HORIZONTAL, 6)
        header.append(apply_btn)
        header.append(reset_btn)
        root = Gtk.Box.new(Gtk.Orientation.VERTICAL, 8)
        root.append(header)
        root.append(self.layouts_box)
        root.append(add_layout)
        self.set_child(root)

    def on_reset(self, *_):
        for child in list(self.layouts_box.get_children()):
            self.layouts_box.remove(child)
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "layouts.example.json")
        layouts, errors = parse_layouts_json(open(path).read())
        if not errors:
            for layout in layouts:
                self.layouts_box.append(LayoutCard(layout))

    def on_apply(self, *_):
        layouts = [card.to_dict() for card in self.layouts_box.get_children() if isinstance(card, LayoutCard)]
        errors = validate_layouts({"layouts": layouts})
        if errors:
            dialog = Gtk.AlertDialog.new("Invalid layouts", "\n".join(errors))
            dialog.set_title("Validation failed")
            dialog.show()
            return
        try:
            write_and_reconfigure(layouts)
        except Exception as exc:
            Gtk.AlertDialog.new("Failed to write kwinrc", str(exc)).show()
            return
        Gtk.AlertDialog.new("Applied", "layoutsJson written and KWin reconfigured.").show()


class App(Gtk.Application):
    def do_activate(self):
        win = Window(self)
        win.present()


def main():
    App().run(sys.argv)


if __name__ == "__main__":
    main()
