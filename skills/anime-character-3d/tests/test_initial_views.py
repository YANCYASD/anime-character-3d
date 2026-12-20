"""Reference-only screens, with no mesh or target renderer."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_initial_views import check, trig_bounds
from review_io import load


class InitialViews(unittest.TestCase):
    def setUp(self):
        self.path = ROOT / "assets/initial-views.template.json"
        self.data = json.loads(self.path.read_text("utf8"))
        self.data.pop("example")
        self.front, self.side, self.top = self.data["views"]
        self.pitch = self.data["checks"][1]

    def test_example_and_invalid_identifiers(self):
        with self.assertRaises(ValueError):
            load(self.path)
        self.pitch["target"] = "front"
        with self.assertRaises(ValueError):
            check(self.data)

    def test_scale_independent(self):
        for view, f in zip(self.data["views"], [2, 0.5, 1.5]):
            for k in view["spans"]:
                view["spans"][k] *= f
            view["error_px"] *= f
        out = check(self.data)
        self.assertEqual(out["status"], "measured")
        self.assertFalse(out["camera_recovered"])

    def test_ortho_conflict_both_directions(self):
        self.top["spans"]["height"] = 600
        for pitch in (81, -81):
            self.pitch["degrees"] = pitch
            out = check(self.data)
            self.assertEqual(out["status"], "fail")
            self.assertGreater(out["checks"]["top-pitch"]["gap"], 0)

    def test_wrong_pose_and_missing_region(self):
        self.top.update(pose="bent")
        self.top["spans"]["height"] = 600
        self.pitch.update(caveat="arms raised")
        row = check(self.data)["checks"]["top-pitch"]
        self.assertTrue(row["outside_bounds"])
        self.assertEqual(row["status"], "untested")
        self.side["spans"].pop("eye_to_floor")
        self.assertIn("missing", check(self.data)["checks"]["eye-level"])

    def test_yaw_and_angle_uncertainty(self):
        self.pitch.update(mode="yaw", degrees=90, angle_error_deg=0)
        self.top.update(spans={"width": 220, "height": 1000})
        self.assertEqual(check(self.data)["status"], "measured")
        self.top["spans"]["width"] = 450
        self.assertEqual(check(self.data)["status"], "fail")
        self.assertEqual(trig_bounds(89, 3)[1][1], 1)

    def test_invariant_needs_justification(self):
        self.side.update(pose="arms-down")
        for test in self.data["checks"]:
            test["caveat"] = "arm pose differs"
        with self.assertRaises(KeyError):
            check(self.data)
        self.data["checks"][0]["why_invariant"] = "arm pose leaves eye level unchanged"
        self.side["spans"]["eye_to_floor"] = 780
        self.assertEqual(check(self.data)["checks"]["eye-level"]["status"], "fail")
