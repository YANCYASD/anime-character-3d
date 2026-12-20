"""Compare intervals for the same normalized measurement in compatible views."""

from review_io import load, name, number, run, unique


def check(data):
    issues, missing = [], []
    for key, group in unique(data["comparisons"], "id").items():
        name(group["basis"])
        obs = unique(group["samples"], "view")
        bounds = []
        for view, row in obs.items():
            if row["status"] in ("occluded", "inferred"):
                continue
            if row["status"] != "visible":
                raise ValueError(view)
            x, e = number(row["value"]), number(row["uncertainty"], 0)
            bounds.append((x - e, x + e, view))
        if len(bounds) < 2:
            missing.append(key)
            continue
        left, right = max(bounds), min(bounds, key=lambda b: b[1])
        gap = left[0] - right[1]
        if gap > 1e-12:
            issues.append({"id": key, "views": [left[2], right[2]], "gap": gap})
    return {
        "status": "fail" if issues else "untested" if missing else "pass",
        "conflicts": issues,
        "insufficient": missing,
    }


if __name__ == "__main__":
    run(lambda path: check(load(path)), "references")
