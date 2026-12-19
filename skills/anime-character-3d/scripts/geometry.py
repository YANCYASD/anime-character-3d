"""Screen embedded, uncompressed GLB triangle primitives without welding seams."""
import math
import struct
from collections import Counter
from rig import index


def read(d, binary, key, shape, types, weights=False):
    a = index(d["accessors"], key, "accessor")
    if "sparse" in a or "bufferView" not in a:
        raise ValueError("不支持 sparse 或无 bufferView 的数据")
    v = index(d["bufferViews"], a["bufferView"], "bufferView")
    if v["buffer"] != 0 or "EXT_meshopt_compression" in v.get("extensions", {}):
        raise ValueError("需先解压或内嵌缓冲区")
    t = a["componentType"]
    if a["type"] != shape or t not in types or a.get("normalized", False) != (weights and t != 5126):
        raise ValueError(f"accessor {key} 类型或归一化标志不符")
    fmt = struct.Struct("<" + {"SCALAR":"1","VEC3":"3","VEC4":"4"}[shape] +
                        {5121:"B",5123:"H",5125:"I",5126:"f"}[t])
    start, offset, size = v.get("byteOffset", 0), a.get("byteOffset", 0), v["byteLength"]
    step, count = v.get("byteStride", fmt.size), a["count"]
    if (min(start, offset) < 0 or step < fmt.size or count < 1 or
            offset + (count-1)*step + fmt.size > size or start + size > len(binary)):
        raise ValueError(f"accessor {key} 数据越界")
    rows = [fmt.unpack_from(binary, start+offset+i*step) for i in range(count)]
    if weights and t != 5126:
        scale = 255 if t == 5121 else 65535
        rows = [tuple(x/scale for x in row) for row in rows]
    return rows


def check_weights(d, binary, attrs, skin, count, tolerance):
    sets = {k[7:] for k in attrs if k.startswith("JOINTS_")}
    if not sets or sets != {k[8:] for k in attrs if k.startswith("WEIGHTS_")} or (
            sets != {str(i) for i in range(len(sets))}):
        raise ValueError("关节和权重属性缺失或不配对")
    sums = [0.] * count
    for k in sorted(sets):
        js = read(d, binary, attrs["JOINTS_"+k], "VEC4", (5121, 5123))
        ws = read(d, binary, attrs["WEIGHTS_"+k], "VEC4", (5121, 5123, 5126), True)
        if len(js) != count or len(ws) != count:
            raise ValueError("关节或权重数量不符")
        for i, (j, w) in enumerate(zip(js, ws)):
            if max(j) >= len(skin["joints"]) or any(not math.isfinite(x) or x < 0 for x in w):
                raise ValueError(f"顶点 {i} 关节越界或权重非法")
            sums[i] += sum(w)
    max_error = max(abs(s-1) for s in sums)
    if max_error > tolerance:
        i = next(i for i,s in enumerate(sums) if abs(s-1) > tolerance)
        raise ValueError(f"顶点 {i} 权重和为 {sums[i]}")
    return max_error


def topology(points, ids):
    if not ids or len(ids)%3 or min(ids)<0 or max(ids)>=len(points):
        raise ValueError("三角形索引数量或范围错误")
    if any(not math.isfinite(x) for p in points for x in p):
        raise ValueError("非有限顶点坐标")
    parents = list(range(len(points)))
    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i
    edges, degenerate = Counter(), 0
    for a,b,c in zip(*[iter(ids)]*3):
        u,v,w = points[a], points[b], points[c]
        x,y,z = (i-j for i,j in zip(v,u))
        r,s,t = (i-j for i,j in zip(w,u))
        if (y*t-z*s, z*r-x*t, x*s-y*r) == (0,0,0):
            degenerate += 1
        for i,j in ((a,b),(b,c),(c,a)):
            edges[min(i,j),max(i,j)] += 1
            parents[root(i)] = root(j)
    return dict(vertices=len(points), triangles=len(ids)//3, islands=len({root(i) for i in ids}),
                unused=len(points)-len(set(ids)), repeated_positions=len(points)-len(set(points)),
                boundary_edges=sum(n==1 for n in edges.values()),
                edges_over_two_faces=sum(n>2 for n in edges.values()), degenerate=degenerate)


def screen(d, binary, primitive, skin):
    if primitive.get("mode",4)!=4 or "KHR_draco_mesh_compression" in primitive.get("extensions",{}):
        raise ValueError("仅支持未压缩 TRIANGLES")
    attrs = primitive["attributes"]
    points = read(d,binary,attrs["POSITION"],"VEC3",(5126,))
    ids = ([r[0] for r in read(d,binary,primitive["indices"],"SCALAR",(5121,5123,5125))]
           if "indices" in primitive else range(len(points)))
    result = topology(points,ids)
    if skin is not None:
        result["max_weight_error"] = check_weights(d,binary,attrs,skin,len(points),1e-4)
    return result
