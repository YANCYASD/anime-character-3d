"""Shared command-line conventions for optional character review tools."""

import argparse
import json
import math
from pathlib import Path


def number(x, minimum=None):
    if (
        type(x) not in (float, int)
        or not math.isfinite(x)
        or (minimum is not None and x < minimum)
    ):
        raise ValueError(f"无效数值 {x!r}")
    return x


def name(x):
    if not isinstance(x, str) or not x.strip():
        raise ValueError("缺少名称或版本")
    return x


def unique(items, key):
    if not isinstance(items, list) or not items:
        raise ValueError(f"需要非空列表 {key}")
    result = {}
    for item in items:
        k = name(item[key] if key else item)
        if k in result:
            raise ValueError(f"重复记录 {k}")
        result[k] = item
    return result


def object_map(pairs):
    out = {}
    for k, value in pairs:
        if k in out:
            raise ValueError(f"重复键 {k}")
        out[k] = value
    return out


def load(path):
    data = json.loads(Path(path).read_text("utf-8-sig"), object_pairs_hook=object_map)
    if not isinstance(data, dict) or data.get("example", False) is not False:
        raise ValueError("请用项目数据替换模板，移除 example 标记")
    return data


def run(fn, *fields):
    parser = argparse.ArgumentParser(description=fn.__doc__)
    for field in fields:
        parser.add_argument(field)
    args = parser.parse_args()
    try:
        result = fn(*(getattr(args, f) for f in fields))
        print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))
        raise SystemExit(
            {"pass": 0, "measured": 0, "fail": 1, "untested": 3}[result["status"]]
        )
    except (
        OSError,
        KeyError,
        TypeError,
        ValueError,
        IndexError,
        AttributeError,
        ArithmeticError,
        ImportError,
    ) as exc:
        parser.error(str(exc))
