"""Recommend a comparable version without silently relaxing hard requirements."""

from review_io import load, name, number, run, unique


def compare(data):
    metrics = unique(data["metrics"], "id")
    steps = unique(data["versions"], "id")
    if len(steps) < 2:
        raise ValueError("至少需要两个版本")
    window = data.get("patience", 2)
    if type(window) is not int or window < 1:
        raise ValueError("patience 必须为正整数")
    best = None
    stale = 0
    incomplete = False
    rows = []
    for key, step in steps.items():
        if name(step["setup"]) != name(data["setup"]):
            raise ValueError("更换基准后需重测旧版")
        values = step["values"]
        if values.keys() != metrics.keys():
            incomplete = True
            stale = 0
            rows.append(
                {
                    "version": key,
                    "status": "untested",
                    "discrepancy": sorted(values.keys() ^ metrics.keys()),
                    "best": best,
                }
            )
            continue
        better, worse, violations = [], [], []
        for k, spec in metrics.items():
            current = number(values[k])
            eps = number(spec["epsilon"], 0)
            sign = {"min": -1, "max": 1}[spec["goal"]]
            if "limit" in spec and sign * (current - number(spec["limit"])) < -1e-12:
                violations.append(k)
            if best is not None:
                gain = (current - steps[best]["values"][k]) * sign
                if gain > eps + 1e-12:
                    better.append(k)
                if gain < -eps - 1e-12:
                    worse.append(k)
        promote = not violations and (best is None or (better and not worse))
        stale = 0 if promote else stale + 1
        if promote:
            best = key
        rows.append(
            {
                "version": key,
                "best": best,
                "improved": better,
                "regressed": worse,
                "violations": violations,
                "status": "fail" if worse or violations else "measured",
                "revisit_cause": stale >= window,
            }
        )
    status = rows[-1]["status"]
    if incomplete and status != "fail":
        status = "untested"
    return {"status": status, "best": best, "history": rows}


if __name__ == "__main__":
    run(lambda path: compare(load(path)), "history")
