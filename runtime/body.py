"""Front elevation of the female reference figure. All rendering is local."""

import argparse
import json
import math
from pathlib import Path

import eidos_native as native


def build(
    height_mm=1595.4,
    heads=native.REFERENCE_HEADS,
    factors=None,
    width=1024,
    height=1536,
    fill=0.9,
    *,
    adaptive_head=False,
    youth=0.0,
):
    if not (math.isfinite(fill) and fill > 0 and width > 0 and height > 0):
        raise ValueError("invalid viewport or fill")
    factors = factors or {}
    m, points = native.female_body(height_mm, heads, factors)
    shape = native.head_profile(
        m["head_height"], m["shoulder_width"], adaptive_head, youth
    )
    m["head_width"] = shape["width_mm"]
    for side, sign in (("l", -1), ("r", 1)):
        points["head_" + side] = (
            sign * m["head_width"] / 2,
            shape["widest_y"] * m["head_height"],
        )
    scale = height * fill / height_mm
    top = (height - height * fill) / 2
    pixels = {
        k: (width / 2 + x * scale, top + y * scale) for k, (x, y) in points.items()
    }
    if not all(math.isfinite(v) for point in pixels.values() for v in point):
        raise ValueError("non-finite viewport projection")
    return {
        "head_style": {"adaptive_head": adaptive_head, "youth": youth, "shape": shape},
        "profile": "aist-1991-92-female-v1",
        "heads": heads,
        "factors": factors,
        "measurements_mm": m,
        "points_mm": points,
        "points_px": pixels,
        "viewport": {"width": width, "height": height, "fill": fill},
    }


def svg(data):
    v = data["viewport"]
    w, h = v["width"], v["height"]
    p = data["points_px"]
    cx, top = p["top"]
    u = h / 1536

    def xy(name):
        x, y = p[name]
        return f"{x:.5f},{y:.5f}"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        "<title>Eidos / Female reference · front elevation</title>",
        '<rect width="100%" height="100%" fill="#f5f6f2"/>',
    ]
    add = parts.append
    bottom = p["sole_r"][1]
    add(f'<path d="M{cx} {top} V{bottom}" stroke="#aab6ba" stroke-dasharray="6 6"/>')
    guides = [
        "top",
        "chin",
        "shoulder_r",
        "waist_r",
        "hip_r",
        "crotch",
        "knee_r",
        "ankle_r",
        "sole_r",
    ]
    for name in guides:
        y = p[name][1]
        add(
            f'<path d="M{w * 0.16} {y} H{w * 0.84}" stroke="#c6d1d3" stroke-width="{u}"/>'
        )
    # The curved envelope is illustrative. Each segment passes through its anchors.
    add(f'<g fill="#d8eae6" stroke="#28776d" stroke-width="{2.5 * u}">')
    for side in ("r", "l"):

        def pt(key, side=side):
            return p[key + "_" + side]

        x, y = pt("head")
        chin = p["chin"][1]
        shape = data.get("head_style", {}).get("shape", {})
        cheek_y = y + (chin - y) * shape.get("cheek", 0.5)
        jaw_x = cx + (x - cx) * shape.get("jaw", 0.45)
        crown = shape.get("crown", 2 / 3)
        dome = f"Q{x} {top} {x} {y}"
        if crown != 2 / 3:
            dome = f"C{cx + crown * (x - cx)} {top} {x} {y - crown * (y - top)} {x} {y}"
        curve_head = f"M{cx} {top} {dome} C{x} {cheek_y} {jaw_x} {chin} {cx} {chin}"
        add(f'<path stroke="none" d="{curve_head}Z"/>')
        add(f'<path fill="none" d="{curve_head}"/>')
        sx, sy = pt("shoulder")
        wx, wy = pt("waist")
        hx, hy = pt("hip")
        kx, ky = pt("knee")
        ax, ay = pt("ankle")
        cy = p["crotch"][1]
        nx = cx + (x - cx) * shape.get("neck", 0.52)
        neck_y = sy - (sy - chin) * shape.get("shoulder_lift", 0.0)
        r = (kx - cx) * 0.47
        a = r * 0.7
        add(f'<path stroke="none" d="M{cx} {chin} H{nx} V{sy} H{cx}Z"/>')
        shoulder_x, _ = pt("arm")
        ex, ey = pt("elbow")
        tx, ty = pt("wrist")
        radius = sx - shoulder_x
        arm_curve = (
            f"M{shoulder_x} {sy} H{sx} L{ex + radius * 0.65} {ey} "
            f"Q{tx + radius * 0.8} {(ey + ty) / 2} {tx + radius * 0.42} {ty} "
            f"H{tx - radius * 0.42} Q{tx - radius * 0.8} {(ey + ty) / 2} {ex - radius * 0.65} {ey} "
            f"L{shoulder_x - radius} {sy + (ey - sy) * 0.24}"
        )
        add(f'<path d="{arm_curve}"/>')
        curve = (
            f"M{nx} {chin} Q{nx} {neck_y} {shoulder_x} {sy} "
            f"C{shoulder_x - radius * 0.25} {(sy + wy) / 2} {wx} {(sy + wy) / 2} {wx} {wy} "
            f"C{wx} {(wy + hy) / 2} {hx} {(wy + hy) / 2} {hx} {hy} "
            f"Q{hx} {(hy + ky) / 2} {kx + r} {ky} "
            f"C{kx + 1.6 * r} {(2 * ky + ay) / 3} {ax + a} {(ky + 2 * ay) / 3} {ax + a} {ay} "
            f"L{ax + 1.7 * a} {bottom} H{ax - a} V{ay} "
            f"Q{kx - 1.6 * r} {(ky + ay) / 2} {kx - r} {ky} Q{cx} {(cy + ky) / 2} {cx} {cy}"
        )
        add(f'<path stroke="none" d="{curve} L{cx} {chin}Z"/>')
        add(f'<path fill="none" d="{curve}"/>')
    add("</g>")
    for side in ("l", "r"):
        for keys in [("arm", "elbow", "wrist"), ("leg", "knee", "ankle", "sole")]:
            line = " ".join(xy(k + "_" + side) for k in keys)
            add(
                f'<polyline points="{line}" stroke="#143c51" stroke-width="{3 * u}" fill="none"/>'
            )
    for x, y in p.values():
        add(f'<circle cx="{x}" cy="{y}" r="{5 * u}" fill="#e36e39"/>')
    edge = max(x for x, y in p.values())
    if w - edge > 182 * u:
        add(
            f'<g font-family="DejaVu Sans, sans-serif" font-size="{20 * u}" fill="#193c4c">'
        )
        for name in guides:
            y = p[name][1]
            if 20 * u < y < h - 12 * u:
                label = name.removesuffix("_r").upper()
                add(
                    f'<text x="{w - 16 * u}" y="{y + 7 * u}" text-anchor="end">{label}</text>'
                )
                add(
                    f'<text x="{16 * u}" y="{y + 7 * u}">{(bottom - y) / (bottom - top) * 100:.1f}%</text>'
                )
        if top > 65 * u:
            add(
                f'<text x="{16 * u}" y="{36 * u}" font-weight="bold">EIDOS   /   FRONT     +     {data["heads"]:.2f} HEADS</text>'
            )
        add("</g>")
    return "\n".join(parts + ["</svg>"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--height-mm", type=float, default=1595.4)
    parser.add_argument("--heads", type=float, default=native.REFERENCE_HEADS)
    parser.add_argument("--adaptive-head", action="store_true")
    parser.add_argument("--youth", type=float, default=0.0)
    parser.add_argument("--width", type=int, default=1024)
    parser.add_argument("--height", type=int, default=1536)
    parser.add_argument("--fill", type=float, default=0.9)
    parser.add_argument("--scale", action="append", default=[], metavar="NAME=FACTOR")
    parser.add_argument("--out", type=Path, default=Path("output/body"))
    args = parser.parse_args()
    try:
        factors = {}
        for item in args.scale:
            key, value = item.split("=", 1)
            factors[key] = float(value)
        data = build(
            args.height_mm,
            args.heads,
            factors,
            args.width,
            args.height,
            args.fill,
            adaptive_head=args.adaptive_head,
            youth=args.youth,
        )
        drawing = svg(data)
        payload = json.dumps(data, indent=2, allow_nan=False)
    except ValueError as error:
        parser.error(str(error))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    for suffix, content in [(".json", payload), (".svg", drawing)]:
        path = Path(str(args.out) + suffix)
        path.write_text(content + "\n", encoding="utf-8")
        print(path)


if __name__ == "__main__":
    main()
