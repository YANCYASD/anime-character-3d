import json
import math
from pathlib import Path
import struct
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
from inspect_glb import inspect
from geometry import screen, topology
from rig import compare
from compare_landmarks import measure
from check_joint_probes import check


class JointProbeTests(unittest.TestCase):
    def setUp(self):
        self.data = dict(unit="mm", layers=["control", "preview"], joints=["index", "thumb"],
                         limits=dict(min_target=1, max_other=0.05, max_reset=0.01))
        self.data["samples"] = [
            dict(layer=layer, joint=joint, target=1, other=0.05, reset=0.01)
            for layer in self.data["layers"] for joint in self.data["joints"]
        ]

    def test_complete_and_missing(self):
        self.assertEqual(check(self.data)["status"], "pass")
        self.data["samples"] = self.data["samples"][:2]
        report = check(self.data)
        self.assertEqual((report["status"], report["planned"], report["passed"]), ("untested", 4, 2))
        self.assertEqual([r["layer"] for r in report["exceptions"]], ["preview", "preview"])

    def test_motion_and_coverage(self):
        for key, value in (("target", 0), ("other", 1), ("reset", 0.2)):
            with self.subTest(key=key):
                sample = dict(self.data["samples"][0], **{key: value})
                report = check(dict(self.data, samples=[sample]))
                self.assertEqual(report["status"], "fail")
                self.assertEqual([r["status"] for r in report["exceptions"]], ["fail"]+["untested"]*3)
                self.assertEqual(report["exceptions"][0][key], value)

    def test_invalid_data(self):
        for value in (True, -1, float("nan"), float("inf")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                check(dict(self.data, samples=[dict(self.data["samples"][0], other=value)]))
        sample = self.data["samples"][0]
        for changes in (dict(joints=[]), dict(layers=["a", "a"]), dict(samples=[sample, sample]),
                        dict(samples=[dict(sample, joint="locator")]),
                        dict(limits=dict(self.data["limits"], min_target=0))):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                check(dict(self.data, **changes))

    def test_example_never_passes(self):
        example = json.loads((ROOT/"assets/joint-probes.template.json").read_text("utf8"))
        with self.assertRaises(ValueError):
            check(example)
        del example["example"]
        self.assertEqual(check(example)["status"], "untested")


class Tests(unittest.TestCase):
    def setUp(self):
        self.data = dict(asset={"version":"2.0"}, nodes=[
            {"children":[1]}, {"translation":[1,0,0]}, {"mesh":0,"skin":0}],
            meshes=[{"primitives":[{"attributes":{}}]}], skins=[{"joints":[0,1]}])
        self.view = json.loads((ROOT/"assets/measurements.template.json").read_text("utf8"))["views"][0]

    def read(self):
        s = json.dumps(self.data).encode()
        s += b" "*(-len(s)%4)
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder)/"fixture.glb"
            file.write_bytes(struct.pack("<4sIII4s",b"glTF",2,20+len(s),len(s),b"JSON")+s)
            return inspect(file)

    def test_invalid_refs(self):
        for key in ("mesh","skin"):
            for i in (-1,9,False,0.5):
                with self.subTest(key=key,i=i), self.assertRaises(ValueError):
                    self.data["nodes"][2][key] = i
                    self.read()
                self.data["nodes"][2][key] = 0

    def test_cycle(self):
        self.data["nodes"][1]["children"]=[0]
        with self.assertRaises(ValueError):
            self.read()

    def test_rotation_and_child(self):
        a=self.read()
        self.data["nodes"][0]["rotation"]=[0,0,math.sqrt(.5),math.sqrt(.5)]
        b=self.read()
        changes=compare(a,b)
        self.assertTrue(changes[0]["local_changed"])
        self.assertEqual(changes[0]["world_distance"],0)
        self.assertFalse(changes[1]["local_changed"])
        self.assertAlmostEqual(b["pose"][1]["world_position"][1],1)
        self.assertAlmostEqual(b["pose"][1]["length_to_parent"],1)

    def test_mismatch(self):
        a=self.read()
        self.data["skins"][0]["joints"].reverse()
        with self.assertRaises(ValueError):
            compare(a,self.read())

    def test_topology(self):
        points=[(0,0,0),(0,1,0),(1,0,0),(0,0,1)]
        closed=topology(points,[0,1,2,0,2,3,0,3,1,1,3,2])
        self.assertEqual(closed["boundary_edges"],0)
        split=topology(points*2,[0,1,2,4,5,6])
        self.assertEqual((split["islands"],split["boundary_edges"],split["repeated_positions"]),(2,6,4))

    def triangle(self,w,j=0):
        data=dict(accessors=[],bufferViews=[])
        blob=bytearray()
        attrs={}
        for name,t,shape,values in [
            ("POSITION",5126,"VEC3",struct.pack("<9f",0,0,0,1,0,0,0,1,0)),
            ("JOINTS_0",5121,"VEC4",bytes([j,0,0,0])*3),
            ("WEIGHTS_0",5126,"VEC4",struct.pack("<4f",*w)*3)]:
            i=len(attrs)
            attrs[name]=i
            data["accessors"].append(dict(componentType=t,type=shape,bufferView=i,count=3))
            data["bufferViews"].append(dict(buffer=0,byteOffset=len(blob),byteLength=len(values)))
            blob.extend(values)
        return screen(data,blob,dict(attributes=attrs),{"joints":[0]})

    def test_weights(self):
        self.assertEqual(self.triangle([1,0,0,0])["max_weight_error"],0)
        for w in ([0,0,0,0],[1.1,-.1,0,0],[float("nan"),0,0,0]):
            with self.assertRaises(ValueError):
                self.triangle(w)
        with self.assertRaises(ValueError):
            self.triangle([1,0,0,0],1)

    def test_landmarks(self):
        rows=measure(self.view)["points"]
        self.assertTrue(rows["eyeL"]["passed"])
        self.assertAlmostEqual(rows["wristL"]["error"],.004)
        self.assertIn("skip",rows["hipL"])
        self.view["render"]["points"]["eyeL"][0]+=10
        self.assertFalse(measure(self.view)["points"]["eyeL"]["passed"])

    def test_missing(self):
        self.view["render"]["points"].clear()
        with self.assertRaises(ValueError):
            measure(self.view)
