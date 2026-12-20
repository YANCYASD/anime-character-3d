"""Validate planned views, held-out marks, and required identity evidence."""

from compare_landmarks import measure
from review_io import load, name, number, run, unique


def identity(view):
    return tuple(name(view[k]) for k in ("view", "pose", "camera"))


def check(plan, data):
    if name(plan["revision"]) != name(data["revision"]):
        raise ValueError("参考版本不匹配")
    expected = unique(plan["views"], "id")
    actual = unique(data["views"], "id") if data["views"] != [] else {}
    if actual.keys() - expected.keys():
        raise ValueError("存在计划外机位，请核实计划")
    priority = unique(plan["features"], "id")
    missing, failed, summary = [], [], {}
    overrides = []
    seen = set()
    for key, spec in expected.items():
        ident = identity(spec)
        if ident in seen:
            raise ValueError(f"重复视图 {ident}")
        seen.add(ident)
        fit = set(unique(spec["fit"], None))
        probes = spec["verify"]
        if not isinstance(probes, dict) or fit.intersection(probes):
            raise ValueError("拟合点与独立复核点必须分开")
        name(spec["projection"])
        number(spec["default_limit"], 0)
        for p, lim in spec["limits"].items():
            if p not in fit.union(probes):
                raise ValueError(f"容差点未声明用途 {p}")
            number(lim, 0)
        if not probes:
            missing.append([key, "无独立复核点"])
        if key not in actual:
            missing.append([key, "缺整个视图"])
            continue
        v = actual[key]
        if (
            ident != identity(v)
            or name(spec["scale_basis"]) != name(v["scale_basis"])
            or spec["projection"] != v["projection"]
        ):
            raise ValueError(f"视图、姿势、相机或尺度不符 {key}")
        # Use predeclared tolerances, not more generous values from a candidate.
        for p in sorted(fit.union(probes)):
            planned = spec["limits"].get(p, spec["default_limit"])
            declared = v.get("limits", {}).get(p, v.get("default_limit", planned))
            if number(declared, 0) != planned:
                overrides.append(
                    {
                        "view": key,
                        "point": p,
                        "declared": declared,
                        "applied_plan": planned,
                    }
                )
        ref, render = v["reference"], v["render"]
        visible = {
            p
            for p in fit.union(probes)
            if v["status"].get(p) == "visible"
            and p in ref["points"]
            and p in render["points"]
        }
        rows = {}
        if visible:
            subset = dict(
                v,
                default_limit=spec["default_limit"],
                limits=spec["limits"],
                status={p: "visible" for p in visible},
                reference=dict(ref, points={p: ref["points"][p] for p in visible}),
            )
            rows = measure(subset)["points"]
        summary[key] = {}
        for pt in sorted(fit.union(probes)):
            r = rows.get(pt)
            if not r or "skip" in r:
                missing.append([key, pt])
                continue
            if not r["passed"]:
                failed.append([key, pt, r])
            if pt in probes:
                region = name(probes[pt])
                if r["error"] > summary[key].get(region, {}).get("error", -1):
                    summary[key][region] = {"point": pt, **r}
    evidence = data.get("features", {})
    for k, feat in priority.items():
        if feat["priority"] not in ("S", "A", "B"):
            raise ValueError(k)
        for view in unique(feat["views"], None):
            if view not in expected:
                raise ValueError(f"特征引用未知视图 {view}")
            if feat["priority"] != "S":
                continue
            obs = evidence.get(k, {}).get(view, {})
            if obs.get("status") == "fail":
                failed.append([view, k])
            elif (
                obs.get("status") != "pass"
                or not isinstance(obs.get("evidence"), str)
                or not obs["evidence"].strip()
            ):
                missing.append([view, k])
    return {
        "status": "fail" if failed else "untested" if missing else "pass",
        "tolerance_overrides": overrides,
        "missing": missing,
        "failed": failed,
        "worst_by_region": summary,
    }


def main(plan, measurements):
    return check(load(plan), load(measurements))


if __name__ == "__main__":
    run(main, "plan", "measurements")
