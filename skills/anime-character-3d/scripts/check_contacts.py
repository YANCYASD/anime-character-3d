"""Screen two triangulated OBJ surface patches in one coordinate system."""

import math
from pathlib import Path

from review_io import number, run
from rig import vector


def sub(a, b):
    return tuple(x - y for x, y in zip(a, b))


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y * w - z * v, z * u - x * w, x * v - y * u


def unit(v):
    length = math.hypot(*v)
    if not length:
        raise ValueError("退化三角面")
    return tuple(x / length for x in v)


def edges(t):
    return list(zip(t, t[1:] + t[:1]))


def normal(t):
    a, b, c = t
    return unit(cross(sub(b, a), sub(c, a)))


def read_mesh(path):
    verts, faces = [], []
    for row in Path(path).read_text("utf-8-sig").splitlines():
        cols = row.partition("#")[0].split()
        if not cols:
            continue
        if cols[0] == "v":
            verts.append(vector(list(map(float, cols[1:4])), 3))
        elif cols[0] == "f":
            ids = [int(k.split("/")[0]) for k in cols[1:]]
            if len(ids) != 3 or any(i == 0 or abs(i) > len(verts) for i in ids):
                raise ValueError("仅支持已三角化且索引有效的 OBJ")
            t = [verts[i - 1 if i > 0 else i] for i in ids]
            normal(t)
            faces.append(t)
    if not faces:
        raise ValueError("缺少三角面")
    return faces


def clamp(t):
    return min(1, max(0, t))


def point_edge(p, a, b):
    d = sub(b, a)
    t = clamp(dot(sub(p, a), d) / dot(d, d))
    return math.hypot(*(x - t * y for x, y in zip(sub(p, a), d)))


def point_face(p, t, n):
    if all(dot(cross(sub(b, a), sub(p, a)), n) >= 0 for a, b in edges(t)):
        return abs(dot(sub(p, t[0]), n))
    return min(point_edge(p, a, b) for a, b in edges(t))


def distance(a, b):
    # Separating axes include the in-plane edge normals for coplanar faces.
    na, nb = normal(a), normal(b)
    da, db = ([sub(y, x) for x, y in edges(t)] for t in (a, b))
    axes = [na, nb] + [cross(x, y) for x in da for y in db]
    axes.extend(cross(n, d) for n, dirs in ((na, da), (nb, db)) for d in dirs)
    for axis in axes:
        u = [dot(p, axis) for p in a]
        v = [dot(p, axis) for p in b]
        if max(u) < min(v) or max(v) < min(u):
            break
    else:
        return 0.0
    # Vertex-face and interior edge-edge pairs exhaust the disjoint case.
    best = min([point_face(p, b, nb) for p in a] + [point_face(q, a, na) for q in b])
    for p, u in zip(a, da):
        for q, v in zip(b, db):
            n = cross(u, v)
            denom = dot(n, n)
            if denom == 0:
                continue
            r = sub(q, p)
            s = dot(cross(r, v), n) / denom
            t = dot(cross(r, u), n) / denom
            if 0 <= s <= 1 and 0 <= t <= 1:
                best = min(best, abs(dot(n, r)) / math.sqrt(denom))
    return best


def boxes(faces):
    for i, t in enumerate(faces, 1):
        axes = list(zip(*t))
        yield [min(k) for k in axes], [max(k) for k in axes], i, t


def screen(first, second, minimum):
    gap = number(float(minimum), 0)
    a, b = read_mesh(first), read_mesh(second)
    right = sorted(boxes(b))
    count = 0
    closest = None
    for low, high, i, t in boxes(a):
        for lo, hi, j, u in right:
            if lo[0] > high[0] + gap:
                break
            if any(hi[k] + gap < low[k] or lo[k] > high[k] + gap for k in range(3)):
                continue
            d = distance(t, u)
            if d <= gap:
                count += 1
                if closest is None or d < closest["gap"]:
                    closest = {"faces": [i, j], "gap": d}
    return {
        "status": "fail" if count else "pass",
        "within_or_touching": count,
        "closest_violation": closest,
        "threshold": gap,
    }


if __name__ == "__main__":
    run(screen, "first_obj", "second_obj", "minimum")
