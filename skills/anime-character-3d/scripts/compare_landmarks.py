"""Compare corresponding screen points after independent uniform calibration."""
import json
import math
import sys
from rig import vector


def measure(view):
    def normalize(frame):
        x, y = vector(frame["origin"], 2)
        height = vector([frame["height_px"]], 1)[0]
        if height <= 0:
            raise ValueError("height_px 必须为正数")
        return {name: ((u-x)/height, (y-v)/height)
                for name, point in frame["points"].items() for u,v in [vector(point, 2)]}
    ref, actual = map(normalize, (view["reference"], view["render"]))
    if not ref or set(ref) != set(view["status"]):
        raise ValueError("基准点和可见性记录不对应")
    rows = {}
    for name, (x,y) in ref.items():
        status = view["status"][name]
        if status in ("inferred", "occluded"):
            rows[name] = {"skip": status}
            continue
        if status != "visible" or name not in actual:
            raise ValueError(f"{name} 缺少可见性或渲染坐标")
        u,v = actual[name]
        error = math.hypot(u-x,v-y)
        limit = vector([view["limits"].get(name, view["default_limit"])],1)[0]
        if limit < 0:
            raise ValueError("容差不能为负")
        rows[name] = dict(dx=u-x, dy=v-y, error=error, limit=limit, passed=error<=limit+1e-12)
    if not any("passed" in r for r in rows.values()):
        raise ValueError("没有可实测点")
    return dict(view=view["view"], pose=view["pose"], points=rows)


if __name__ == "__main__":
    try:
        with open(sys.argv[1], encoding="utf-8-sig") as stream:
            views = json.load(stream)["views"]
        if not views:
            raise ValueError("没有视图")
        results = [measure(v) for v in views]
        print(json.dumps(results, ensure_ascii=False, indent=2, allow_nan=False))
        sys.exit(int(any(not r.get("passed", True) for v in results for r in v["points"].values())))
    except (OSError, ValueError, TypeError, AttributeError, IndexError, KeyError) as exc:
        sys.exit(f"测量数据错误 — {exc}")
