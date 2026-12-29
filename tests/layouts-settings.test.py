import json
import os
import unittest

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from snap_overlay_layouts import parse_layouts_json, validate_layouts, build_layouts_json


class TestLayouts(unittest.TestCase):
    def test_example_is_valid(self):
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "layouts.example.json")
        layouts, errors = parse_layouts_json(open(path).read())
        self.assertEqual(errors, [])
        self.assertEqual(len(layouts), 3)

    def test_invalid_json(self):
        layouts, errors = parse_layouts_json("{bad")
        self.assertEqual(layouts, [])
        self.assertTrue(errors)

    def test_duplicate_id(self):
        data = {"layouts": [
            {"id": "a", "name": "A", "monitors": ["*"], "zones": [{"kind": "quick", "slot": "left"}]},
            {"id": "a", "name": "B", "monitors": ["*"], "zones": [{"kind": "quick", "slot": "right"}]},
        ]}
        self.assertTrue(validate_layouts(data))

    def test_bad_slot(self):
        data = {"layouts": [{"id": "a", "name": "A", "monitors": ["*"],
                            "zones": [{"kind": "quick", "slot": "middle"}]}]}
        self.assertTrue(validate_layouts(data))

    def test_rect_out_of_bounds(self):
        data = {"layouts": [{"id": "a", "name": "A", "monitors": ["*"],
                            "zones": [{"kind": "rect", "x": 50, "y": 0, "w": 51, "h": 10}]}]}
        self.assertTrue(validate_layouts(data))

    def test_empty_icon_rejected(self):
        data = {"layouts": [{"id": "a", "name": "A", "monitors": ["*"],
                            "zones": [{"kind": "quick", "slot": "left", "icon": ""}]}]}
        self.assertTrue(validate_layouts(data))

    def test_roundtrip(self):
        layouts = [{"id": "x", "name": "X", "monitors": ["DP-2"],
                    "zones": [{"kind": "rect", "x": 0, "y": 0, "w": 100, "h": 50, "icon": "1"}]}]
        parsed, errors = parse_layouts_json(build_layouts_json(layouts))
        self.assertEqual(errors, [])
        self.assertEqual(parsed, layouts)


if __name__ == "__main__":
    unittest.main()
