"""Screen reference-only projection hypotheses before building a mesh."""

import math

from review_io import load, name, number, run, unique


def span(view, key):
    value = number(view["spans"][name(key)], 0)
    error = number(view["error_px"], 0)
    if value <= error:
        raise ValueError(f"跨度 {key} 必须大于读图误差")
    return value - error, value + error


def ratio(view, a, b):
    if a == b:
        raise ValueError("跨度和标尺必须不同")
    lo, hi = span(view, a)
    small, large = span(view, b)
    return lo / large, hi / small


def trig_bounds(angle, uncertainty):
    # Bound absolute sin and cos, including extrema inside the interval.
    if abs(angle) > 180 or uncertainty > 90:
        raise ValueError("旋转角需在 ±180° 内，角度误差不超过 90°")
    start, end = angle - uncertainty, angle + uncertainty
    samples = [start, end] + [x for x in range(-270, 271, 90) if start <= x <= end]

    def limits(fn):
        values = [abs(fn(math.radians(x))) for x in samples]
        return min(values), max(values)

    return limits(math.cos), limits(math.sin)


def envelope(front, side, target, test):
    # Express all extents in units of frontal height. The side and front
    # images can have different pixel scales. Only one camera axis changes.
    c, s = trig_bounds(number(test["degrees"]), number(test["angle_error_deg"], 0))
    width = ratio(front, "width", "height")
    depth = ratio(side, "width", "height")
    if test["mode"] == "pitch":
        h = ratio(target, "height", "width")
        observed = (h[0] * width[0], h[1] * width[1])
        rotating = (1.0, 1.0)
    else:
        observed = ratio(target, "width", "height")
        rotating = width
    # Range of a sum lies between the difference and sum of ranges.
    lo = max(
        0.0, c[0] * rotating[0] - s[1] * depth[1], s[0] * depth[0] - c[1] * rotating[1]
    )
    hi = c[1] * rotating[1] + s[1] * depth[1]
    return (lo, hi), observed


def check(data):
    views = unique(data["views"], "id")
    tests = unique(data["checks"], "id")
    rows = {}
    seen = set()
    for view in views.values():
        name(view["pose"])
        for k in view["spans"]:
            span(view, k)
    for key, t in tests.items():
        mode = t["mode"]
        name(t["basis"])
        if mode not in ("ratio", "pitch", "yaw"):
            raise ValueError(mode)
        ids = [name(t["base"]), name(t["target"])]
        if mode != "ratio":
            ids.append(name(t["side"]))
        if len(set(ids)) != len(ids):
            raise ValueError("每项检查需使用不同的视图")
        base, target, *others = [views[k] for k in ids]
        if type(t["comparable"]) is not bool:
            raise ValueError("comparable 应为布尔值")
        same_pose = len({views[k]["pose"] for k in ids}) == 1
        if not same_pose or not t["comparable"]:
            name(t["caveat"])
        reliable = t["comparable"] and (same_pose or mode == "ratio")
        if t["comparable"] and not same_pose and mode == "ratio":
            name(t["why_invariant"])
        try:
            if mode == "ratio":
                a, b = t["probe"], t["scale"]
                expected, actual = ratio(base, a, b), ratio(target, a, b)
            else:
                expected, actual = envelope(base, others[0], target, t)
        except KeyError as exc:
            rows[key] = {"status": "untested", "missing": str(exc)}
            continue
        gap = max(0.0, actual[0] - expected[1], expected[0] - actual[1])
        conflict = gap > 1e-10
        rows[key] = {
            "status": ("fail" if conflict else "measured") if reliable else "untested",
            "mode": mode,
            "views": ids,
            "basis": t["basis"],
            "expected": expected,
            "observed": actual,
            "gap": gap,
            "outside_bounds": conflict,
            "caveat": t.get("caveat", ""),
        }
        if reliable:
            seen.update(ids[:2])
            if mode != "ratio":
                seen.add(ids[2])
    states = {r["status"] for r in rows.values()}
    unchecked = sorted(views.keys() - seen)
    status = (
        "fail"
        if "fail" in states
        else "untested"
        if "untested" in states or unchecked
        else "measured"
    )
    return {
        "status": status,
        "revision": name(data["revision"]),
        "checks": rows,
        "unverified_views": unchecked,
        "camera_recovered": False,
    }


if __name__ == "__main__":
    run(lambda path: check(load(path)), "initial_views")
