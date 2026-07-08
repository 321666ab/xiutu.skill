#!/usr/bin/env python3
"""xiutu 自动修图调度引擎（自带四种风格预设,单文件、可独立运行）。

两个子命令,配合 SKILL.md 的自动流程:

  thumbs   把一批 RAW/JPEG 解码成中性缩略图,拼成一张联系表供判读
  render   按一份 recipe.json(每张图指定风格 + 微调参数)全分辨率出片

风格 style 取值: hamada / velvia / tealorange / moody

recipe.json 结构:
{
  "outdir": "成片",                     # 输出目录
  "items": [
    {"file": "IMG_001.CR2", "style": "hamada",
     "strength": 1.0,                    # 可选,效果强度 0-1
     "overrides": {"exposure": 0.25},    # 可选,覆盖预设里任意参数
     "note": "人像欠曝,滨田+提亮"},      # 可选,仅记录
    ...
  ]
}
"""

import argparse
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

# ------------------------------------------------------------------ 风格预设
STYLES = {
    "hamada": dict(  # 滨田英明风人像:空气感、轻过曝、奶油高光、青绿阴影
        exposure=0.40, temp=6, tint=-3, contrast=-14, black_point=16,
        white_point=252, shadow_color=(-8, 3, 5), highlight_color=(6, 3, -5),
        saturation=0.86, vibrance=0.08, clarity=0.0, glow=0.15,
        vignette=0.0, grain=7.0),
    "velvia": dict(  # 富士 Velvia 正片风:浓郁、深黑场、通透
        exposure=0.0, temp=-2, tint=0, contrast=18, black_point=-6,
        white_point=255, shadow_color=(4, -3, 6), highlight_color=(3, 0, -2),
        saturation=1.28, vibrance=0.15, clarity=0.25, glow=0.0,
        vignette=0.0, grain=3.0),
    "tealorange": dict(  # 电影感青橙:阴影 teal、高光 orange、灰底、轻暗角
        exposure=0.05, temp=3, tint=0, contrast=10, black_point=8,
        white_point=250, shadow_color=(-14, 6, 10), highlight_color=(12, 4, -10),
        saturation=1.06, vibrance=0.10, clarity=0.15, glow=0.06,
        vignette=0.15, grain=4.0),
    "moody": dict(  # 暗调森系:压暗、墨绿、哑光黑、重暗角
        exposure=-0.35, temp=-4, tint=-2, contrast=6, black_point=10,
        white_point=235, shadow_color=(-10, 4, 2), highlight_color=(4, 2, -2),
        saturation=0.78, vibrance=0.10, clarity=0.20, glow=0.0,
        vignette=0.25, grain=8.0),
}

RAW_EXTS = {
    ".raw", ".dng", ".cr2", ".cr3", ".nef", ".nrw", ".arw", ".srf", ".sr2",
    ".raf", ".rw2", ".orf", ".pef", ".ptx", ".x3f", ".srw", ".3fr", ".fff",
    ".iiq", ".mef", ".mos", ".mrw", ".dcr", ".kdc", ".erf", ".rwl",
}
IMG_EXTS = RAW_EXTS | {".jpg", ".jpeg", ".png", ".tif", ".tiff", ".webp"}


# ------------------------------------------------------------------ 读图
def is_raw(path):
    return os.path.splitext(path)[1].lower() in RAW_EXTS


def load_image(path, max_side=None):
    """读入任意图片,返回 (float32 RGB 0-1, exif or None)。
    RAW 走 rawpy(相机白平衡 + sRGB),其余走 Pillow。"""
    if is_raw(path):
        try:
            import rawpy
        except ImportError:
            raise SystemExit("读取 RAW 需要 rawpy:请先运行 pip install rawpy")
        with rawpy.imread(path) as raw:
            rgb = raw.postprocess(use_camera_wb=True, output_bps=16,
                                  no_auto_bright=True, gamma=(2.222, 4.5))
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
            exif = None
    return arr, exif


# ------------------------------------------------------------------ 调色引擎
def _blur(arr, radius):
    im = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8))
    im = im.filter(ImageFilter.GaussianBlur(radius))
    return np.asarray(im).astype(np.float32) / 255.0


def _lum(x):
    return (x[..., 0] * 0.299 + x[..., 1] * 0.587 + x[..., 2] * 0.114)[..., None]


def grade(src, p, strength=1.0):
    x = src.copy()
    h, w = x.shape[:2]
    short_side = min(h, w)

    if p["exposure"]:
        lin = np.power(np.clip(x, 0, 1), 2.2) * (2.0 ** p["exposure"])
        x = np.power(np.clip(lin, 0, 1), 1 / 2.2)

    x[..., 0] *= 1 + p["temp"] * 0.0022
    x[..., 2] *= 1 - p["temp"] * 0.0022
    x[..., 1] *= 1 - p["tint"] * 0.0022
    x = np.clip(x, 0, 1)

    c = p["contrast"] / 100.0
    if c > 0:
        x = x + (x * x * (3 - 2 * x) - x) * c
    elif c < 0:
        x = x + ((0.5 + (x - 0.5) * 0.72) - x) * (-c)
    x = np.clip(x, 0, 1)

    bp, wp = p["black_point"] / 255.0, p["white_point"] / 255.0
    x = np.clip(bp + x * (wp - bp), 0, 1)

    l = _lum(x)
    x = x + ((1 - l) ** 2) * (np.array(p["shadow_color"], np.float32) / 255.0)
    x = x + (l ** 2) * (np.array(p["highlight_color"], np.float32) / 255.0)
    x = np.clip(x, 0, 1)

    l = _lum(x)
    sat_now = np.abs(x - l).max(axis=-1, keepdims=True)
    factor = p["saturation"] + p["vibrance"] * (1 - np.clip(sat_now * 3, 0, 1))
    x = np.clip(l + (x - l) * factor, 0, 1)

    if p["clarity"]:
        base = _blur(x, radius=short_side / 50)
        x = np.clip(x + (x - base) * p["clarity"], 0, 1)

    if p["glow"]:
        soft = _blur(x, radius=short_side / 40)
        x = np.clip(1 - (1 - x) * (1 - soft * p["glow"]), 0, 1)

    if p["vignette"]:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt(((xx / w - 0.5) * 2) ** 2 + ((yy / h - 0.5) * 2) ** 2) / 1.414
        x = np.clip(x * (1 - p["vignette"] * (d ** 2.5))[..., None], 0, 1)

    if p["grain"]:
        rng = np.random.default_rng(7)
        amount = p["grain"] / 255.0 * (short_side / 1200)
        noise = rng.normal(0.0, amount, (h, w, 1)).astype(np.float32)
        x = np.clip(x + noise * (0.35 + 0.65 * (1 - _lum(x))), 0, 1)

    if strength != 1.0:
        x = src + (x - src) * strength
    return np.clip(x, 0, 1)


def _save(arr, path, exif=None):
    im = Image.fromarray((np.clip(arr, 0, 1) * 255).round().astype(np.uint8))
    kw = {"quality": 95, "subsampling": 0}
    if exif:
        kw["exif"] = exif
    im.save(path, **kw)


# ------------------------------------------------------------------ 联系表
def contact_sheet(items, path, cell=520):
    """items: [(名字, float32 数组)]。拼成带编号的网格,存一张 JPEG。"""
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
        sheet.paste(thumb, (x, r * ch + pad + label_h))
        draw.text((c * cw + pad, r * ch + pad + 3), f"{i+1}. {name}",
                  fill=(30, 30, 30), font=font)
    sheet.save(path, quality=88)
    return n


# ------------------------------------------------------------------ 文件收集
def collect(inputs):
    files = []
    for p in inputs:
        if os.path.isdir(p):
            for name in sorted(os.listdir(p)):
                if os.path.splitext(name)[1].lower() in IMG_EXTS:
                    files.append(os.path.join(p, name))
        elif os.path.splitext(p)[1].lower() in IMG_EXTS:
            files.append(p)
    return files


# ------------------------------------------------------------------ thumbs
def cmd_thumbs(args):
    files = collect(args.inputs)
    if not files:
        raise SystemExit("没找到可处理的图片(支持 RAW/JPEG/PNG/TIFF)")
    os.makedirs(args.work, exist_ok=True)
    items, manifest = [], []
    for i, f in enumerate(files, 1):
        arr, _ = load_image(f, max_side=args.size)
        items.append((os.path.basename(f), arr))
        manifest.append({"index": i, "file": os.path.abspath(f)})
        print(f"{i}. {f}")
    sheet = os.path.join(args.work, "_contactsheet.jpg")
    contact_sheet(items, sheet)
    with open(os.path.join(args.work, "manifest.json"), "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    print(f"\n联系表(中性、未调色): {sheet}（共 {len(files)} 张，编号 1-{len(files)}）")
    print(f"清单: {os.path.join(args.work, 'manifest.json')}")


# ------------------------------------------------------------------ render
def cmd_render(args):
    with open(args.recipe, encoding="utf-8") as fh:
        recipe = json.load(fh)
    outdir = recipe.get("outdir", "成片")
    os.makedirs(outdir, exist_ok=True)
    results = []
    for item in recipe["items"]:
        style = item["style"]
        if style not in STYLES:
            raise SystemExit(f"未知风格 '{style}',可选: {', '.join(STYLES)}")
        p = dict(STYLES[style])
        p.update(item.get("overrides", {}) or {})
        src, exif = load_image(item["file"])
        out = grade(src, p, strength=item.get("strength", 1.0))
        stem = os.path.splitext(os.path.basename(item["file"]))[0]
        out_path = os.path.join(outdir, f"{stem}_{style}.jpg")
        _save(out, out_path, exif=exif)
        note = item.get("note", "")
        print(f"已出片: {out_path}  [{style}]" + (f"  — {note}" if note else ""))
        if args.sheet:
            small, _ = load_image(out_path, max_side=560)
            results.append((f"{stem} [{style}]", small))
    if args.sheet and results:
        path = args.sheet if args.sheet is not True else os.path.join(outdir, "_result_sheet.jpg")
        contact_sheet(results, path)
        print(f"\n成片联系表(供抽查): {path}")


# ------------------------------------------------------------------ CLI
def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("thumbs", help="解码为中性缩略图 + 联系表")
    t.add_argument("inputs", nargs="+", help="文件夹或图片(RAW/JPEG…)")
    t.add_argument("--work", default="_xiutu_work", help="工作目录(存联系表与清单)")
    t.add_argument("--size", type=int, default=1400, help="缩略图长边像素,默认 1400")
    t.set_defaults(func=cmd_thumbs)

    r = sub.add_parser("render", help="按 recipe.json 全分辨率出片")
    r.add_argument("recipe", help="recipe.json 路径")
    r.add_argument("--sheet", nargs="?", const=True, default=False,
                   help="额外生成成片联系表供抽查(可跟路径)")
    r.set_defaults(func=cmd_render)

    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
