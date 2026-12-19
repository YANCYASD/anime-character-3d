"""Check measured surface displacements against a planned set of isolated joint tests."""
import json
from pathlib import Path
import sys

from rig import vector


def labels(data, key):
    names = data[key]
    if (not isinstance(names, list) or not names
            or any(not isinstance(s, str) or not s.strip() for s in names)
            or len(set(names)) != len(names)):
        raise ValueError(f"{key} 需要非空且不重复的名称列表")
    return names


def distances(row, keys):
    values = vector([row[key] for key in keys], 3)
    if min(values) < 0:
        raise ValueError("位移与限值必须非负")
    return values


def check(data):
    if data.get("example", False) is not False:
        raise ValueError("请替换模板示例并移除 example")
    unit = data["unit"]
    if not isinstance(unit, str) or not unit.strip():
        raise ValueError("请注明位移单位")
    layers, joints = labels(data, "layers"), labels(data, "joints")
    target, other, reset = distances(data["limits"], ("min_target", "max_other", "max_reset"))
    if target <= 0:
        raise ValueError("目标最小位移必须为正")
    if not isinstance(data["samples"], list):
        raise ValueError("samples 应为数组")
    tests = {(layer, joint): dict(layer=layer, joint=joint, status="untested")
             for layer in layers for joint in joints}
    for sample in data["samples"]:
        key = sample["layer"], sample["joint"]
        if key not in tests or tests[key]["status"] != "untested":
            raise ValueError(f"未计划或重复的试弯记录 {key}")
        a, b, c = distances(sample, ("target", "other", "reset"))
        issues = []
        if a < target:
            issues.append("目标位移不足")
        if b > other:
            issues.append("其他末端误动")
        if c > reset:
            issues.append("复位超差")
        if issues:
            tests[key].update(status="fail", issues=issues, target=a, other=b, reset=c)
        else:
            tests[key]["status"] = "pass"

    rows = [r for r in tests.values() if r["status"] != "pass"]
    status = "untested" if rows else "pass"
    if any(r["status"] == "fail" for r in rows):
        status = "fail"
    return dict(status=status, unit=unit, planned=len(tests), passed=len(tests)-len(rows), exceptions=rows)


if __name__ == "__main__":
    try:
        result = check(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8-sig")))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        sys.exit(int(result["status"] != "pass"))
    except (OSError, ValueError, TypeError, AttributeError, IndexError, KeyError, OverflowError) as exc:
        sys.exit(f"试弯数据错误 — {exc}")
