#!/usr/bin/env python3
"""滨田英明风人像调色 —— 空气感、轻过曝、低反差、奶油高光、青绿阴影（Portra 400 质感）。

用法:
  python3 apply.py 图片.CR2                   # RAW 直接读，输出 图片_hamada.jpg
  python3 apply.py 图片.CR2 --preview 2000    # 先出小图快速试色（秒级）
  python3 apply.py *.NEF -o out/              # 批量输出到目录
  python3 apply.py 图片.ARW --strength 0.7    # 效果减弱到 70%
  python3 apply.py 图片.DNG --compare         # 附带前后对比图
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
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

RAW_EXTS = {
    ".raw", ".dng", ".cr2", ".cr3", ".nef", ".nrw", ".arw", ".srf", ".sr2",
    ".raf", ".rw2", ".orf", ".pef", ".ptx", ".x3f", ".srw", ".3fr", ".fff",
    ".iiq", ".mef", ".mos", ".mrw", ".dcr", ".kdc", ".erf", ".rwl",
}


def is_raw(path):
    return os.path.splitext(path)[1].lower() in RAW_EXTS


def load_image(path, max_side=None):
    """读入任意图片，返回 (float32 RGB 0-1, exif or None)。
    RAW 走 rawpy 去马赛克(相机白平衡 + sRGB)，JPEG/TIFF 走 Pillow。"""
    if is_raw(path):
        try:
            import rawpy
        except ImportError:
            raise SystemExit(
                "读取 RAW 需要 rawpy：请先运行  pip install rawpy"
            )
        with rawpy.imread(path) as raw:
            rgb = raw.postprocess(
                use_camera_wb=True,      # 用相机记录的白平衡，颜色更准
                output_bps=16,           # 16bit 解码，调色不易断层
                no_auto_bright=True,     # 关掉自动提亮，曝光交给预设控制
                gamma=(2.222, 4.5),      # 标准 sRGB gamma，和 JPEG 路径同域
            )
        arr = rgb.astype(np.float32) / 65535.0
        exif = None
    else:
        img = Image.open(path)
        exif = img.info.get("exif")
        img = ImageOps.exif_transpose(img).convert("RGB")
        arr = np.asarray(img).astype(np.float32) / 255.0

    if max_side:
        h, w = arr.shape[:2]
        if max(h, w) > max_side:
            scale = max_side / max(h, w)
            im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
            im = im.resize((round(w * scale), round(h * scale)), Image.LANCZOS)
            arr = np.asarray(im).astype(np.float32) / 255.0
            exif = None  # 尺寸变了，原 EXIF 缩略图/尺寸不再匹配
    return arr, exif


def _blur(arr, radius):
    im = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8))
    im = im.filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(im).astype(np.float32) / 255.0


def _lum(x):
    return (x[..., 0] * 0.299 + x[..., 1] * 0.587 + x[..., 2] * 0.114)[..., None]


def grade(src, p, strength=1.0):
    """src: float32 RGB 0-1 数组。返回同形状 float32 数组。"""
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

    # 7) 清晰度：大半径局部对比，风光通透感（半径随分辨率自适应）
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

    # 10) 胶片颗粒：暗部略多、高光略少，接近真实负片（强度随分辨率归一，大图不会看不见）
    if p["grain"]:
        rng = np.random.default_rng(7)
        amount = p["grain"] / 255.0 * (short_side / 1200)
        noise = rng.normal(0.0, amount, (h, w, 1)).astype(np.float32)
        weight = 0.35 + 0.65 * (1 - _lum(x))
        x = np.clip(x + noise * weight, 0, 1)

    if strength != 1.0:
        x = src + (x - src) * strength
    return np.clip(x, 0, 1)


def _out_path(in_path, out_arg, tag, ext):
    stem, _ = os.path.splitext(os.path.basename(in_path))
    name = f"{stem}_{tag}{ext}"
    if out_arg:
        if os.path.isdir(out_arg) or out_arg.endswith(os.sep):
            os.makedirs(out_arg, exist_ok=True)
            return os.path.join(out_arg, name)
        return out_arg
    return os.path.join(os.path.dirname(in_path) or ".", name)


def _save(arr, path, exif=None):
    im = Image.fromarray((np.clip(arr, 0, 1) * 255).round().astype(np.uint8))
    kw = {"quality": 95, "subsampling": 0}  # 不做色度抽样，颜色过渡更干净
    if exif:
        kw["exif"] = exif
    im.save(path, **kw)


def contact_sheet(items, path, cell=520):
    """items: [(名字, float32 数组)]。拼成带文件名的网格,存成一张 JPEG。
    用于一次性看完整批预览效果,省得逐张看。"""
    n = len(items)
    cols = math.ceil(math.sqrt(n))
    rows = math.ceil(n / cols)
    pad, label_h = 10, 22
    cw, ch = cell, cell + label_h
    sheet = Image.new("RGB", (cols * cw + pad, rows * ch + pad), (245, 245, 245))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.load_default(size=15)
    except TypeError:
        font = ImageFont.load_default()
    for i, (name, arr) in enumerate(items):
        r, c = divmod(i, cols)
        thumb = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
        thumb.thumbnail((cell, cell), Image.LANCZOS)
        x = c * cw + pad + (cell - thumb.width) // 2
        y = r * ch + pad + label_h
        sheet.paste(thumb, (x, y))
        draw.text((c * cw + pad, r * ch + pad + 3), f"{i+1}. {name}",
                  fill=(30, 30, 30), font=font)
    sheet.save(path, quality=88)
    print(f"联系表: {path}（共 {n} 张，编号 1-{n}）")


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("inputs", nargs="+", help="输入图片，支持 RAW(CR2/NEF/ARW/RAF/DNG…)、JPEG、TIFF")
    ap.add_argument("-o", "--output", help="输出文件（单张）或目录（批量）")
    ap.add_argument("--strength", type=float, default=1.0, help="整体效果强度 0-1，默认 1.0")
    ap.add_argument("--preview", type=int, metavar="像素",
                    help="快速预览：把长边缩到该像素再处理（如 2000），秒出，用于试色")
    ap.add_argument("--exposure", type=float, help="覆盖预设曝光（EV）")
    ap.add_argument("--saturation", type=float, help="覆盖预设饱和度（1.0 为不变）")
    ap.add_argument("--contrast", type=float, help="覆盖预设对比度（-100..100）")
    ap.add_argument("--grain", type=float, help="覆盖预设颗粒强度（0 为关闭）")
    ap.add_argument("--compare", action="store_true", help="同时输出左右对比图 *_compare.jpg")
    ap.add_argument("--contact", metavar="文件", help="把这批结果拼成一张联系表 JPEG（配 --preview 批量试色最省事）")
    args = ap.parse_args()

    p = dict(PRESET)
    for key in ("exposure", "saturation", "contrast", "grain"):
        v = getattr(args, key)
        if v is not None:
            p[key] = v

    sheet_items = []
    for in_path in args.inputs:
        src, exif = load_image(in_path, max_side=args.preview)
        result = grade(src, p, strength=args.strength)

        out_path = _out_path(in_path, args.output, SUFFIX, ".jpg")
        _save(result, out_path, exif=exif)
        print(f"已输出: {out_path}")

        if args.contact:
            sheet_items.append((os.path.basename(in_path), result))

        if args.compare:
            h, w = src.shape[:2]
            pair = np.ones((h, w * 2 + 8, 3), np.float32)
            pair[:, :w] = src
            pair[:, w + 8:] = result
            cmp_path = os.path.splitext(out_path)[0] + "_compare.jpg"
            _save(pair, cmp_path)
            print(f"对比图: {cmp_path}")

    if sheet_items:
        contact_sheet(sheet_items, args.contact)


if __name__ == "__main__":
    main()
