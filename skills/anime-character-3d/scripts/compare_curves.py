"""Measure ordered 2D open polylines in a shared coordinate frame."""

import math

from review_io import load, number, run, unique
from rig import vector


def resample(points, count):
    pts, arc = [], []
    for p in points:
        v = vector(p, 2)
        if pts and pts[-1] == v:
            continue
        arc.append(arc[-1] + math.dist(pts[-1], v) if pts else 0)
        pts.append(v)
    if len(pts) < 2 or pts[0] == pts[-1]:
        raise ValueError("需要非零长度开曲线")
    out, j = [], 1
    for i in range(count):
        t = arc[-1] * i / (count - 1)
        while j < len(pts) - 1 and arc[j] < t:
            j += 1
        f = (t - arc[j - 1]) / (arc[j] - arc[j - 1])
        out.append([a + (b - a) * f for a, b in zip(pts[j - 1], pts[j])])
    return out


def tangent(line, i):
    x, y = line[i]
    u, v = line[i + 1]
    if (x, y) == (u, v):
        raise ValueError("采样切线退化，请分段")
    return math.atan2(v - y, u - x)


def check(data):
    reports = {}
    n = data.get("samples", 101)
    if type(n) is not int or not 3 <= n <= 4096:
        raise ValueError("samples 应为 3 至 4096")
    for key, row in unique(data["curves"], "id").items():
        a, b = (resample(row[k], n) for k in ("reference", "render"))
        errors = [math.dist(x, y) for x, y in zip(a, b)]
        worst = errors.index(max(errors))
        angles = []
        for i in range(n - 1):
            angles.append(
                abs(
                    math.degrees(
                        math.remainder(tangent(a, i) - tangent(b, i), math.tau)
                    )
                )
            )
        stats = {
            "mean": sum(errors) / n,
            "p95": sorted(errors)[math.ceil(0.95 * n) - 1],
            "maximum": errors[worst],
            "tangent_deg": max(angles),
        }
        limits = row["limits"]
        if not limits or not limits.keys() <= stats.keys():
            raise ValueError("需要有效的曲线容差")
        exceeded = [k for k, v in limits.items() if stats[k] > number(v, 0) + 1e-10]
        reports[key] = dict(
            **stats,
            fraction=worst / (n - 1),
            reference=a[worst],
            render=b[worst],
            tangent_start=angles.index(max(angles)) / (n - 1),
            exceeded=exceeded,
        )
    bad = any(row["exceeded"] for row in reports.values())
    return {"status": "fail" if bad else "pass", "curves": reports}


if __name__ == "__main__":
    run(lambda path: check(load(path)), "curves")
