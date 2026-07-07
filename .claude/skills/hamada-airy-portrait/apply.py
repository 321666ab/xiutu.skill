#!/usr/bin/env python3
"""滨田英明风人像调色 —— 空气感、轻过曝、低反差、奶油高光、青绿阴影（Portra 400 质感）。

用法:
  python3 apply.py 照片.jpg                  # 输出 照片_hamada.jpg
  python3 apply.py a.jpg b.jpg -o out/       # 批量输出到目录
  python3 apply.py 照片.jpg --strength 0.7   # 效果减弱到 70%
  python3 apply.py 照片.jpg --compare        # 附带前后对比图
"""

PRESET = dict(
    exposure=0.40,          # 轻过曝，胶片宽容度的亮法
    temp=6, tint=-3,        # 微暖 + 偏一点绿，Portra 的底味
    contrast=-14,           # 压平反差，空气感的核心
    black_point=16,         # 黑场抬起，褪色的雾面黑
    white_point=252,        # 白场基本保留，画面要透
    shadow_color=(-8, 3, 5),    # 阴影渗一点青绿
    highlight_color=(6, 3, -5), # 高光染奶油暖调
    saturation=0.86, vibrance=0.08,  # 整体降饱和，但补回低饱和处的血色
    clarity=0.0,            # 人像不加清晰度，皮肤要软
    glow=0.15,              # 柔光晕，高光轻微化开
    vignette=0.0,
    grain=7.0,              # 细腻负片颗粒
)
SUFFIX = "hamada"
import argparse
import os
import sys

import numpy as np
from PIL import Image, ImageFilter, ImageOps


def _blur(arr, radius):
    im = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8))
    im = im.filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(im).astype(np.float32) / 255.0


def _lum(x):
    return (x[..., 0] * 0.299 + x[..., 1] * 0.587 + x[..., 2] * 0.114)[..., None]


def grade(img, p, strength=1.0):
    src = np.asarray(img).astype(np.float32) / 255.0
    x = src.copy()
    h, w = x.shape[:2]
    short_side = min(h, w)

    # 1) 曝光（近似线性空间，单位 EV）
    if p["exposure"]:
        lin = np.power(np.clip(x, 0, 1), 2.2)
        lin = lin * (2.0 ** p["exposure"])
        x = np.power(np.clip(lin, 0, 1), 1 / 2.2)

    # 2) 白平衡：色温（暖+/冷-）与色调（洋红+/绿-）
    x[..., 0] *= 1 + p["temp"] * 0.0022
    x[..., 2] *= 1 - p["temp"] * 0.0022
    x[..., 1] *= 1 - p["tint"] * 0.0022
    x = np.clip(x, 0, 1)

    # 3) 对比度：正值走 S 曲线，负值向灰压平（空气感）
    c = p["contrast"] / 100.0
    if c > 0:
        x = x + (x * x * (3 - 2 * x) - x) * c
    elif c < 0:
        x = x + ((0.5 + (x - 0.5) * 0.72) - x) * (-c)
    x = np.clip(x, 0, 1)

    # 4) 黑白场：黑场抬起=胶片褪色感，白场压低=高光更收敛
    bp = p["black_point"] / 255.0
    wp = p["white_point"] / 255.0
    x = np.clip(bp + x * (wp - bp), 0, 1)

    # 5) 分离色调：阴影/高光分别染色（值为 RGB 偏移，0-255 尺度）
    l = _lum(x)
    sh_mask = (1 - l) ** 2
    hi_mask = l ** 2
    x = x + sh_mask * (np.array(p["shadow_color"], np.float32) / 255.0)
    x = x + hi_mask * (np.array(p["highlight_color"], np.float32) / 255.0)
    x = np.clip(x, 0, 1)

    # 6) 饱和度 + 自然饱和度（vibrance 优先补低饱和像素，保护已浓的颜色和肤色）
    l = _lum(x)
    sat_now = np.abs(x - l).max(axis=-1, keepdims=True)
    factor = p["saturation"] + p["vibrance"] * (1 - np.clip(sat_now * 3, 0, 1))
    x = np.clip(l + (x - l) * factor, 0, 1)

    # 7) 清晰度：大半径局部对比，风光通透感
    if p["clarity"]:
        base = _blur(x, radius=short_side / 50)
        x = np.clip(x + (x - base) * p["clarity"], 0, 1)

    # 8) 柔光晕：高光轻微溢出，胶片镜头的柔（人像空气感关键）
    if p["glow"]:
        soft = _blur(x, radius=short_side / 40)
        x = 1 - (1 - x) * (1 - soft * p["glow"])
        x = np.clip(x, 0, 1)

    # 9) 暗角
    if p["vignette"]:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt(((xx / w - 0.5) * 2) ** 2 + ((yy / h - 0.5) * 2) ** 2) / 1.414
        x = x * (1 - p["vignette"] * (d ** 2.5))[..., None]
        x = np.clip(x, 0, 1)

    # 10) 胶片颗粒：暗部略多、高光略少，接近真实负片
    if p["grain"]:
        rng = np.random.default_rng(7)
        noise = rng.normal(0.0, p["grain"] / 255.0, (h, w, 1)).astype(np.float32)
        weight = 0.35 + 0.65 * (1 - _lum(x))
        x = np.clip(x + noise * weight, 0, 1)

    out = src + (x - src) * strength
    return Image.fromarray((np.clip(out, 0, 1) * 255).round().astype(np.uint8))


def _out_path(in_path, out_arg, tag):
    stem, _ = os.path.splitext(os.path.basename(in_path))
    name = f"{stem}_{tag}.jpg"
    if out_arg:
        if os.path.isdir(out_arg) or out_arg.endswith(os.sep):
            os.makedirs(out_arg, exist_ok=True)
            return os.path.join(out_arg, name)
        return out_arg
    return os.path.join(os.path.dirname(in_path) or ".", name)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("inputs", nargs="+", help="输入图片（可多张）")
    ap.add_argument("-o", "--output", help="输出文件（单张）或目录（批量）")
    ap.add_argument("--strength", type=float, default=1.0, help="整体效果强度 0-1，默认 1.0")
    ap.add_argument("--exposure", type=float, help="覆盖预设曝光（EV）")
    ap.add_argument("--saturation", type=float, help="覆盖预设饱和度（1.0 为不变）")
    ap.add_argument("--contrast", type=float, help="覆盖预设对比度（-100..100）")
    ap.add_argument("--grain", type=float, help="覆盖预设颗粒强度（0 为关闭）")
    ap.add_argument("--compare", action="store_true", help="同时输出左右对比图 *_compare.jpg")
    args = ap.parse_args()

    p = dict(PRESET)
    for key in ("exposure", "saturation", "contrast", "grain"):
        v = getattr(args, key)
        if v is not None:
            p[key] = v

    for in_path in args.inputs:
        img = Image.open(in_path)
        exif = img.info.get("exif")
        img = ImageOps.exif_transpose(img).convert("RGB")
        result = grade(img, p, strength=args.strength)

        out_path = _out_path(in_path, args.output, SUFFIX)
        save_kw = {"quality": 95}
        if exif:
            save_kw["exif"] = exif
        result.save(out_path, **save_kw)
        print(f"已输出: {out_path}")

        if args.compare:
            pair = Image.new("RGB", (img.width * 2 + 8, img.height), "white")
            pair.paste(img, (0, 0))
            pair.paste(result, (img.width + 8, 0))
            cmp_path = os.path.splitext(out_path)[0] + "_compare.jpg"
            pair.save(cmp_path, quality=90)
            print(f"对比图: {cmp_path}")


if __name__ == "__main__":
    main()
