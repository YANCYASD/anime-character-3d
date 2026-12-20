"""Exercise the same CLI boundaries used by an artist's external tools."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_contacts import distance


class FirstPass(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)

        def asset(name):
            doc = json.loads(
                (ROOT / "assets" / f"{name}.template.json").read_text("utf8")
            )
            doc.pop("example")
            return doc

        self.plan = asset("first-pass")
        self.record = asset("measurements")
        self.record["features"]["jaw"]["front-A"].update(
            status="pass", evidence="front overlay"
        )
        self.v = self.record["views"][0]
        self.spec = self.plan["views"][0]

    def run_cli(self, tool, *args, code=0):
        params = []
        for i, obj in enumerate(args):
            if isinstance(obj, dict):
                path = self.folder / f"{i}.json"
                path.write_text(json.dumps(obj), "utf8")
                obj = path
            params.append(str(obj))
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "-X",
                "utf8",
                ROOT / "scripts" / f"{tool}.py",
                *params,
            ],
            cwd=self.folder,
            check=False,
            capture_output=True,
            encoding="utf8",
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        if code != 2:
            return json.loads(result.stdout)
        self.assertNotIn("Traceback", result.stderr)

    def cover(self, code=0):
        return self.run_cli("check_coverage", self.plan, self.record, code=code)

    def test_demo_and_duplicates(self):
        self.run_cli(
            "compare_landmarks", ROOT / "assets/measurements.template.json", code=2
        )
        self.run_cli(
            "check_coverage",
            ROOT / "assets/first-pass.template.json",
            self.record,
            code=2,
        )
        self.record["views"].append(self.v)
        self.run_cli("compare_landmarks", self.record, code=2)
        self.cover(2)

    def test_missing_view_and_duplicate_camera(self):
        view = dict(self.spec, id="extra", view="side")
        self.plan["views"].append(view)
        self.assertEqual(self.cover(3)["missing"][0][0], "extra")
        view["view"] = "front"
        self.cover(2)

    def test_single_eye_is_not_a_full_review(self):
        self.v["status"] = {"eyeL": "visible"}
        for k in ("reference", "render"):
            self.v[k]["points"] = {"eyeL": self.v[k]["points"]["eyeL"]}
        single = self.run_cli("compare_landmarks", self.record)
        self.assertTrue(single[0]["points"]["eyeL"]["passed"])
        self.assertIn(["front-A", "ankleL"], self.cover(3)["missing"])

    def test_fit_has_no_independent_evidence(self):
        self.spec.update(verify={}, limits={})
        self.assertEqual(self.cover(3)["status"], "untested")
        self.spec["verify"] = {"crown": "head"}
        self.cover(2)

    def test_missed_anchor_and_feature(self):
        self.v["render"]["points"].pop("ankleL")
        self.record["features"] = {}
        missing = self.cover(3)["missing"]
        self.assertIn(["front-A", "ankleL"], missing)
        self.assertIn(["front-A", "jaw"], missing)
        self.v["status"]["ankleL"] = "inferred"
        self.cover(3)

    def test_plan_tolerance_wins(self):
        r = self.cover()
        self.assertAlmostEqual(r["worst_by_region"]["front-A"]["hands"]["error"], 0.004)
        self.v["render"]["points"]["ankleL"][0] += 15
        self.v["default_limit"] = 1
        r = self.cover(1)
        self.assertEqual(r["failed"][0][1], "ankleL")
        self.assertIn("ankleL", [x["point"] for x in r["tolerance_overrides"]])

    def test_stale_camera_and_revision(self):
        self.v["camera"] = "new"
        self.cover(2)
        self.v["camera"] = self.spec["camera"]
        self.record["revision"] = "new"
        self.cover(2)

    def test_conflicting_reference_ranges(self):
        a = {"view": "a", "value": 0.7, "uncertainty": 0.01, "status": "visible"}
        b = dict(a, view="b", value=0.72)
        data = {"comparisons": [{"id": "waist", "basis": "body", "samples": [a, b]}]}
        self.run_cli("check_reference_consistency", data)
        b["value"] = 0.75
        self.assertAlmostEqual(
            self.run_cli("check_reference_consistency", data, code=1)["conflicts"][0][
                "gap"
            ],
            0.03,
        )
        b["status"] = "occluded"
        self.run_cli("check_reference_consistency", data, code=3)

    def test_curves_midpoint_and_sampling(self):
        ref = [[0, 0], [8, 0]]
        c = {
            "id": "jaw",
            "reference": ref,
            "render": [[0, 0], [1, 0], [8, 0]],
            "limits": {"maximum": 0.1},
        }
        doc = {"curves": [c]}
        self.run_cli("compare_curves", doc)
        c["render"][1] = [4, 3]
        stats = self.run_cli("compare_curves", doc, code=1)["curves"]["jaw"]
        self.assertAlmostEqual(stats["maximum"], 3)
        self.assertAlmostEqual(stats["fraction"], 0.5)
        self.assertGreater(stats["tangent_deg"], 30)
        c["render"] = [[0, 0], [0, 0]]
        self.run_cli("compare_curves", doc, code=2)

    def test_best_not_last_and_stagnation(self):
        doc = {
            "setup": "a",
            "metrics": [
                {"id": "x", "goal": "min", "epsilon": 0.1},
                {"id": "y", "goal": "max", "epsilon": 0.02},
            ],
            "versions": [
                {"id": str(i), "setup": "a", "values": {"x": x, "y": y}}
                for i, (x, y) in enumerate(
                    [(4, 0.9), (2, 0.91), (1.95, 0.9), (1, 0.85)]
                )
            ],
        }
        result = self.run_cli("compare_revisions", doc, code=1)
        self.assertEqual(result["best"], "1")
        self.assertTrue(result["history"][-1]["revisit_cause"])
        del doc["versions"][-1]["values"]["y"]
        self.run_cli("compare_revisions", doc, code=3)
        doc["versions"][2]["setup"] = "changed"
        self.run_cli("compare_revisions", doc, code=2)

    def test_limits_and_missing_middle(self):
        doc = {
            "setup": "a",
            "metrics": [
                {"id": "jaw", "goal": "min", "epsilon": 1},
                {"id": "bangs", "goal": "min", "epsilon": 1, "limit": 2},
            ],
            "versions": [
                {"id": str(i), "setup": "a", "values": {"jaw": x, "bangs": y}}
                for i, (x, y) in enumerate([(6, 1), (4, 1.8), (2, 2.6)])
            ],
        }
        result = self.run_cli("compare_revisions", doc, code=1)
        self.assertEqual(result["best"], "1")
        self.assertEqual(result["history"][2]["violations"], ["bangs"])
        del doc["versions"][1]["values"]["jaw"]
        doc["versions"][2]["values"]["bangs"] = 1.5
        result = self.run_cli("compare_revisions", doc, code=3)
        self.assertEqual(result["best"], "2")
        self.assertEqual(result["history"][1]["status"], "untested")

    def test_contact_edge_face_and_obb(self):
        t = [[0, 0, 0], [2, 0, 0], [0, 2, 0]]
        cases = [
            ([[0.5, 0.5, -2], [0.5, 0.5, 2], [1, 0.5, 2]], 0),
            ([[2, 0, 0], [3, 0, 0], [2, 1, 0]], 0),
            ([[1, 2, 0], [2, 1, 0], [2, 2, 0]], 2**-0.5),
            ([[0.2, 0.2, 1], [0.3, 0.4, 1], [2, 2, 1]], 1),
            ([[1, -1, 1], [1, 1, 1], [1, 0, 2]], 1),
        ]
        for u, want in cases:
            self.assertAlmostEqual(distance(t, u), want)
            self.assertAlmostEqual(distance(u, t), want)

    def test_contacts_files(self):
        a = self.folder / "a.obj"
        b = self.folder / "b.obj"
        a.write_text("v 0 0 0\nv 2 0 0\nv 0 2 0\nf 1 2 3")
        b.write_text("v 0 0 1\nv 2 0 1\nv 0 2 1\nf -3 -2 -1")
        self.run_cli("check_contacts", a, b, 0.9)
        self.run_cli("check_contacts", a, b, 1, code=1)
        b.write_text("v 0 0 0\nf 1 1 1")
        self.run_cli("check_contacts", a, b, 0, code=2)

    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow")
    def test_masked_palette(self):
        from PIL import Image

        im = Image.new("RGBA", (3, 1), (20, 30, 40, 255))
        im.putpixel((1, 0), (0, 0, 0, 0))
        im.putpixel((2, 0), (255, 255, 0, 255))
        im.save(self.folder / "sheet.png")
        mask = Image.new("L", im.size, 255)
        mask.putpixel((2, 0), 0)
        mask.save(self.folder / "lit.png")
        doc = {"image": "sheet.png", "regions": [{"id": "hair", "mask": "lit.png"}]}
        rows = self.run_cli("extract_palette", doc)["regions"]["hair"]
        self.assertEqual(rows, [{"srgb": "#141E28", "share": 1}])

    @unittest.skipUnless(
        all(importlib.util.find_spec(m) for m in ("PIL", "numpy", "scipy")),
        "image dependencies",
    )
    def test_silhouette_one_pixel_shift(self):
        from PIL import Image

        for i in [0, 1]:
            im = Image.new("L", (8, 8))
            im.paste(255, (2 + i, 2, 5 + i, 5))
            im.save(self.folder / f"{i}.png")
        stats = self.run_cli(
            "compare_silhouettes", "0.png", "1.png", "diff.png", 0.8, 0, code=1
        )
        self.assertAlmostEqual(stats["iou"], 0.5)
        self.assertEqual(stats["max_px"], 1)
        with Image.open(self.folder / "diff.png") as im:
            self.assertNotEqual(im.getpixel((2, 2)), im.getpixel((5, 2)))
        self.run_cli("compare_silhouettes", "0.png", "0.png", "same.png", 1, 0)
