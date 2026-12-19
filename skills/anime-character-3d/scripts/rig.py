"""glTF column-major transforms and joint hierarchy, default pose only."""
import math

IDENTITY = [int(i % 5 == 0) for i in range(16)]


def index(items, i, label):
    if type(i) is not int or not 0 <= i < len(items):
        raise ValueError(f"{label} 索引越界或类型错误 {i!r}")
    return items[i]


def vector(v, length):
    if not isinstance(v, list) or len(v) != length or not all(
        type(x) in (float, int) and math.isfinite(x) for x in v
    ):
        raise ValueError(f"需要 {length} 个有限数值")
    return v


def multiply(a, b):
    return [sum(a[row + 4*k]*b[4*col + k] for k in range(4))
            for col in range(4) for row in range(4)]


def local(n):
    if "matrix" in n:
        if any(k in n for k in ("translation", "rotation", "scale")):
            raise ValueError("matrix 与 TRS 同时存在")
        return vector(n["matrix"], 16)
    x, y, z, w = vector(n.get("rotation", [0, 0, 0, 1]), 4)
    if abs(math.hypot(x, y, z, w)-1) > 1e-4:
        raise ValueError("旋转四元数未归一化")
    s = vector(n.get("scale", [1, 1, 1]), 3)
    t = vector(n.get("translation", [0, 0, 0]), 3)
    m = [1-2*(y*y+z*z), 2*(x*y+w*z), 2*(x*z-w*y), 0,
         2*(x*y-w*z), 1-2*(x*x+z*z), 2*(y*z+w*x), 0,
         2*(x*z+w*y), 2*(y*z-w*x), 1-2*(x*x+y*y), 0]
    return [v*s[i//4] for i, v in enumerate(m)] + t + [1]


def skeleton(nodes, skins):
    joints, parent, world = set(), {}, {}
    for skin in skins:
        if "skeleton" in skin:
            index(nodes, skin["skeleton"], "skeleton")
        ids = skin["joints"]
        for j in ids:
            index(nodes, j, "joint")
        if not ids or len(ids) != len(set(ids)):
            raise ValueError("空或重复的关节列表")
        joints.update(ids)
    for i, n in enumerate(nodes):
        for ch in n.get("children", []):
            index(nodes, ch, "child")
            if ch in parent:
                raise ValueError(f"节点 {ch} 存在多个父引用")
            parent[ch] = i
    matrices = [local(n) for n in nodes]
    for i in range(len(nodes)):
        chain, seen = [], set()
        while i is not None and i not in world:
            if i in seen:
                raise ValueError("节点层级存在环")
            seen.add(i)
            chain.append(i)
            i = parent.get(i)
        m = world[i] if i is not None else IDENTITY
        for k in reversed(chain):
            m = world[k] = multiply(m, matrices[k])
    result = []
    for j in sorted(joints):
        p = parent.get(j)
        while p is not None and p not in joints:
            p = parent.get(p)
        pos = world[j][12:15]
        result.append(dict(id=j, name=nodes[j].get("name", f"#{j}"),
                           parent=parent.get(j), parent_joint=p,
                           local_rotation_xyzw=None if "matrix" in nodes[j] else
                           nodes[j].get("rotation", [0, 0, 0, 1]),
                           local_matrix=matrices[j], world_matrix=world[j], world_position=pos,
                           length_to_parent=math.dist(pos, world[p][12:15]) if p is not None else None))
    return result


def compare(a, b):
    def signature(r):
        return [(j["id"], j["name"], j["parent"], j["parent_joint"]) for j in r["pose"]]
    if signature(a) != signature(b) or a["skin_joints"] != b["skin_joints"]:
        raise ValueError("关节标识、层级或蒙皮映射不同，需先人工映射")
    changes = []
    for x, y in zip(a["pose"], b["pose"]):
        local_delta, world_delta = [max(abs(i-j) for i, j in zip(x[key], y[key]))
                                    for key in ("local_matrix", "world_matrix")]
        if max(local_delta, world_delta) > 1e-6:
            changes.append(dict(id=x["id"], name=x["name"], local_changed=local_delta > 1e-6,
                                world_distance=math.dist(x["world_position"], y["world_position"])))
    return changes
