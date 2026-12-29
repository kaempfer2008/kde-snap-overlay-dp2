"""Pure validation/build helpers for kde-snap-overlay-dp2 layouts.

Mirrors parseLayoutsJson in contents/code/main.js (all-or-nothing).
No Gtk/KWin imports, so it is unit-testable with plain python3.
"""

import json

ZONE_IDS = ["left", "right", "top", "bottom",
            "topLeft", "topRight", "bottomLeft", "bottomRight"]
KINDS = ("quick", "rect")


def validate_layouts(data):
    """Return a list of error strings; empty means valid. Never raises."""
    errors = []
    if not isinstance(data, dict):
        return ["layouts.json: top level must be an object with a layouts array"]
    layouts = data.get("layouts")
    if not isinstance(layouts, list) or not layouts:
        return ["layouts.json: layouts must be a non-empty array"]
    seen_ids = []
    for i, layout in enumerate(layouts):
        where = f"layouts[{i}]"
        if not isinstance(layout, dict):
            errors.append(f"{where}: layout must be an object")
            continue
        lid = layout.get("id")
        if not isinstance(lid, str) or not lid:
            errors.append(f"{where}: id must be a non-empty string")
        elif lid in seen_ids:
            errors.append(f"{where}: duplicate id '{lid}'")
        else:
            seen_ids.append(lid)
        name = layout.get("name")
        if not isinstance(name, str) or not name:
            errors.append(f"{where}: name must be a non-empty string")
        monitors = layout.get("monitors")
        if not isinstance(monitors, list) or not monitors:
            errors.append(f"{where}: monitors must be a non-empty array")
        else:
            for m, mon in enumerate(monitors):
                if not isinstance(mon, str) or not mon:
                    errors.append(f"{where}: monitors[{m}] must be a non-empty string")
        zones = layout.get("zones")
        if not isinstance(zones, list) or not zones:
            errors.append(f"{where}: zones must be a non-empty array")
            continue
        for z, zone in enumerate(zones):
            zwhere = f"{where}.zones[{z}]"
            if not isinstance(zone, dict):
                errors.append(f"{zwhere}: zone must be an object")
                continue
            if "icon" in zone and (not isinstance(zone["icon"], str) or not zone["icon"]):
                errors.append(f"{zwhere}: icon must be a non-empty string when present")
            kind = zone.get("kind")
            if kind == "quick":
                if zone.get("slot") not in ZONE_IDS:
                    errors.append(f"{zwhere}: quick slot must be one of {', '.join(ZONE_IDS)}")
            elif kind == "rect":
                bad = False
                for field in ("x", "y", "w", "h"):
                    v = zone.get(field)
                    if not isinstance(v, (int, float)) or isinstance(v, bool) or v != v or v in (float("inf"), float("-inf")):
                        errors.append(f"{zwhere}: rect {field} must be a finite number")
                        bad = True
                if not bad:
                    if zone["x"] < 0:
                        errors.append(f"{zwhere}: rect x must be >= 0")
                    if zone["y"] < 0:
                        errors.append(f"{zwhere}: rect y must be >= 0")
                    if zone["w"] <= 0:
                        errors.append(f"{zwhere}: rect w must be > 0")
                    if zone["h"] <= 0:
                        errors.append(f"{zwhere}: rect h must be > 0")
                    if zone["x"] + zone["w"] > 100:
                        errors.append(f"{zwhere}: rect x + w must be <= 100")
                    if zone["y"] + zone["h"] > 100:
                        errors.append(f"{zwhere}: rect y + h must be <= 100")
            else:
                errors.append(f"{zwhere}: kind must be 'quick' or 'rect'")
    return errors


def parse_layouts_json(text):
    """Parse JSON text; return (layouts, errors) like the JS parser."""
    if not isinstance(text, str):
        return [], ["layouts.json: input is not a string"]
    try:
        parsed = json.loads(text)
    except ValueError as exc:
        return [], [f"layouts.json: invalid JSON: {exc}"]
    if not isinstance(parsed, dict):
        return [], ["layouts.json: top level must be an object with a layouts array"]
    errors = validate_layouts(parsed)
    if errors:
        return [], errors
    return parsed["layouts"], []


def build_layouts_json(layouts):
    """Serialize a layouts list to the JSON string stored in kwinrc."""
    return json.dumps({"layouts": layouts}, indent=2, ensure_ascii=False)
