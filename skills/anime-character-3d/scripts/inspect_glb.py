"""Read-only GLB 2.0 inventory and optional geometry checks. No external resources are loaded."""
import argparse
import json
import os
import struct
import sys


from rig import index, skeleton, compare, vector
from geometry import screen


def inspect(path, deep=False):
    with open(path, "rb") as stream:
        magic, version, size, length, kind = struct.unpack("<4sIII4s", stream.read(20))
        if magic != b"glTF" or version != 2 or kind != b"JSON":
            raise ValueError("需要以 JSON 块开头的 GLB 2.0 文件")
        if size != os.fstat(stream.fileno()).st_size or length > size - 20 or length % 4:
            raise ValueError("文件或 JSON 块长度不匹配")
        data = json.loads(stream.read(length).decode("utf-8"))

        if deep:
            length, kind = struct.unpack("<I4s", stream.read(8))
            buffer = data["buffers"][0]
            if kind != b"BIN\x00" or "uri" in buffer or not 0 <= length-buffer["byteLength"] <= 3:
                raise ValueError("需要内嵌的 BIN 数据块")
            if stream.tell()+length > size:
                raise ValueError("BIN 块越界")
            binary = stream.read(buffer["byteLength"])
    nodes = data.get("nodes", [])
    meshes = data.get("meshes", [])
    skins = data.get("skins", [])
    pose = skeleton(nodes, skins)
    geometry = []
    morphs = {}
    skinned = static = unnamed = 0
    for ni, node in enumerate(nodes):
        skin = None
        if "skin" in node:
            skin = index(skins, node["skin"], f"node {ni} skin")
            if "mesh" not in node:
                raise ValueError(f"node {ni} 有 skin 但没有 mesh")
        if "mesh" not in node:
            continue
        mesh = index(meshes, node["mesh"], f"node {ni} mesh")
        if "skin" in node:
            skinned += 1
        else:
            static += 1
        counts = {len(p.get("targets", [])) for p in mesh["primitives"]}
        if len(counts) != 1:
            raise ValueError(f"node {ni} 图元为空或形态键数量不一致")
        count = counts.pop()
        if deep:
            for pi, p in enumerate(mesh["primitives"]):
                name = node.get("name", f"#{ni}")
                try:
                    geometry.append(dict(node=ni, name=name, primitive=pi, **screen(data, binary, p, skin)))
                except (ValueError, KeyError) as e:
                    raise ValueError(f"node {ni} {name} primitive {pi} — {e}") from e
        extras = mesh.get("extras")
        names = extras.get("targetNames", []) if isinstance(extras, dict) else []
        weights = node.get("weights", mesh.get("weights", [0.0] * count))
        vector(weights, count)
        for i, value in enumerate(weights):
            if i >= len(names) or not names[i]:
                unnamed += 1
                continue
            morphs.setdefault(names[i], []).append(value)
    return {
        "file": os.path.basename(path),
        "meshes": len(meshes),
        "skinned_nodes": skinned,
        "static_mesh_nodes": static,
        "skins": len(skins),
        "joint_count": len(pose),
        "joint_names": [j["name"] for j in pose],
        "skin_joints": [s["joints"] for s in skins],
        "pose": pose,
        "geometry": geometry if deep else None,
        "unnamed_morph_instances": unnamed,
        "morphs": {name: {"instances": len(v), "min": min(v), "max": max(v)}
                   for name, v in sorted(morphs.items())},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="只读检查 GLB 骨架和形态键")
    parser.add_argument("files", nargs="+")
    parser.add_argument("--deep", action="store_true", help="逐图元检查几何与权重")
    parser.add_argument("--compare", action="store_true", help="逐个与首个文件的默认姿势对比")
    args = parser.parse_args()
    if args.compare and len(args.files) < 2:
        parser.error("--compare 至少需要两个文件")
    try:
        results = []
        for path in args.files:
            r = inspect(path, args.deep)
            if args.compare and results:
                r["changed_joints"] = compare(results[0], r)
            results.append(r)
        print(json.dumps(results, ensure_ascii=False, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError, struct.error, OverflowError) as exc:
        print(f"{path} — {exc}", file=sys.stderr)
        sys.exit(1)
