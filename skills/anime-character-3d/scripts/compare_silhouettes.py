"""Compare two aligned binary masks. Never rescale or realign inputs."""

from pathlib import Path

from review_io import number, run


def mask(path):
    import numpy as np
    from PIL import Image

    with Image.open(path) as im:
        if im.mode not in ("1", "L"):
            raise ValueError("需要灰度或二值蒙版，白色为前景")
        m = np.asarray(im.convert("L")) >= 128
    if not m.any() or m.all():
        raise ValueError("蒙版需要前景和背景")
    return m


def compare(reference, render, heatmap, min_iou, max_px):
    import numpy as np
    from PIL import Image
    from scipy.ndimage import binary_erosion, distance_transform_edt

    target = number(float(min_iou), 0)
    limit = number(float(max_px), 0)
    if target > 1:
        raise ValueError("IoU 范围 0 至 1")
    a, b = mask(reference), mask(render)
    if a.shape != b.shape:
        raise ValueError("画布尺寸不一致")
    iou = float((a & b).sum() / (a | b).sum())
    ea, eb = a ^ binary_erosion(a), b ^ binary_erosion(b)
    ab, ba = distance_transform_edt(~eb) * ea, distance_transform_edt(~ea) * eb
    distances = np.concatenate([ab[ea], ba[eb]])
    delta = np.maximum(ab, ba)
    y, x = np.unravel_index(delta.argmax(), delta.shape)
    peak = float(distances.max())
    image = np.zeros((*a.shape, 3), dtype=np.uint8)
    image[a & b] = (45, 45, 45)
    image[a & ~b] = (40, 120, 215)
    image[b & ~a] = (205, 60, 45)
    image[:, :, 1] += np.uint8(110 * delta / max(peak, 1))
    with Path(heatmap).open("xb") as f:
        Image.fromarray(image).save(f, format="PNG")
    return {
        "status": "pass" if iou >= target and peak <= limit else "fail",
        "iou": iou,
        "mean_px": float(distances.mean()),
        "p95_px": float(np.percentile(distances, 95)),
        "max_px": peak,
        "worst_xy": [int(x), int(y)] if peak else None,
    }


if __name__ == "__main__":
    run(compare, "reference", "render", "heatmap", "min_iou", "max_px")
