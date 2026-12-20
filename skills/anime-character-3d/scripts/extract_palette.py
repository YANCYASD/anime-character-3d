"""Extract frequent sRGB colour groups within labelled grayscale regions."""

from collections import Counter
from pathlib import Path

from review_io import load, run, unique


def palette(path):
    from PIL import Image

    path = Path(path)
    data = load(path)
    with Image.open(path.parent / data["image"]) as im:
        rgba = im.convert("RGBA")
    out = {}
    for k, spec in unique(data["regions"], "id").items():
        with Image.open(path.parent / spec["mask"]) as mask:
            if mask.mode not in ("1", "L") or mask.size != rgba.size:
                raise ValueError(f"蒙版格式或尺寸不符 {k}")
            area = mask.convert("L").point(lambda p: 255 if p >= 128 else 0)
        box = area.getbbox()
        if not box:
            raise ValueError(k)
        colors = Counter()
        sums = {}
        for y in range(box[1], box[3]):
            for x in range(box[0], box[2]):
                r, g, b, a = rgba.getpixel((x, y))
                if a >= 128 and area.getpixel((x, y)):
                    group = (r // 16, g // 16, b // 16)
                    colors[group] += 1
                    acc = sums.setdefault(group, [0, 0, 0])
                    for i, v in enumerate((r, g, b)):
                        acc[i] += v
        if not colors:
            raise ValueError(f"无有效区域 {k}")
        top = colors.most_common(5)
        out[k] = [
            {
                "srgb": "#" + "".join(f"{round(c / n):02X}" for c in sums[rgb]),
                "share": n / colors.total(),
            }
            for rgb, n in top
        ]
    return {"status": "measured", "regions": out}


if __name__ == "__main__":
    run(palette, "palette_json")
