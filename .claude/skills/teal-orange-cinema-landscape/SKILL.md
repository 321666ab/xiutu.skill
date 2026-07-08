---
name: teal-orange-cinema-landscape
description: Teal & Orange 电影感风光调色——阴影青蓝、高光暖橙、灰底黑场、轻暗角,适合海岸、黄昏、公路、城市边缘的自然风光。当用户要求"电影感""青橙色调""大片感""cinematic"时使用。
---

# Teal & Orange 电影感风光调色

好莱坞调色台的经典配方,预设已特调:

- **青橙对撞**:阴影推 teal(-14R +6G +10B),高光推 orange(+12R -10B)
- **灰底**:黑场抬 8,电影胶片没有纯黑
- **镜头感**:轻柔光晕 0.06 + 暗角 0.15 聚拢视线

## 使用流程

1. 确认依赖:`python3 -c "import PIL, numpy, rawpy"`,缺则 `pip install pillow numpy rawpy`(`rawpy` 用于读取 RAW,只处理 JPEG/TIFF 时可不装)
2. 运行(脚本与本文件同目录):

   ```bash
   python3 apply.py 照片.jpg --compare
   ```

3. 发 `*_compare.jpg` 给用户确认,按反馈调参重跑;批量输出用 `-o 目录/`

## RAW / 大图工作流(重要)

脚本能直接读 RAW(CR2/CR3/NEF/ARW/RAF/RW2/ORF/DNG…),用相机白平衡 + 16bit 解码。但 4000 万像素全分辨率处理一张要 20~50 秒,**试色时别用全图**:

```bash
# 1) 先用小图秒级试色,反复调到满意
python3 apply.py 照片.CR2 --preview 2000 --compare

# 2) 定稿后再对全分辨率跑一次(不加 --preview),批量用 -o 目录/
python3 apply.py 照片.CR2 -o 成片/
```

- `--preview 2000`:长边缩到 2000 像素再处理,4 秒出图,专门用来试参数
- 输出统一是高质量 JPEG(q95、无色度抽样);要在 PS/LR 里继续精修,建议在那边直接调 RAW,本工具定位是一键出成片

## Claude 自动流程(一句话触发)

用户说“**用<风格>预览这批图 <目录>**”“**帮我试色**”这类 → 走**预览阶段**:

```bash
python3 apply.py <目录>/* --preview 1400 -o <目录>/_preview/ --contact <目录>/_preview/_sheet.jpg
```

然后**只读那一张 `_sheet.jpg` 联系表**(全批拼成一张,带编号),按编号汇报效果、问用户哪些要留/要调。
**不要逐张读全分辨率成片**——那样费 token 且没必要。

用户说“**就这样出成片**”“**定稿**”“**导出**” → 走**定稿阶段**(全分辨率、不加 --preview):

```bash
python3 apply.py <选中的图...> -o <目录>/成片/        # 只出选中的
python3 apply.py <目录>/* -o <目录>/成片/             # 整批出
```

用户要单张微调(“第 3 张再灰一点”)→ 对那张加参数重跑预览,再更新联系表给用户看。

## 调参对照

| 用户反馈 | 怎么调 |
|---|---|
| "青橙味太重" | `--strength 0.7` |
| "不够电影" | 改 `PRESET`:`shadow_color=(-20, 8, 14)`、`highlight_color=(16, 5, -14)` |
| "太灰" | `--contrast 16`(预设 10) |
| "暗角太重" | 改 `PRESET` 里 `vignette=0.08` 或 0 |

裁成 2.35:1 电影画幅可以再加一层氛围,用户提到"电影画幅/加黑边"时用 PIL 裁剪或加上下黑条。

## 审美提示

- 最适合:黄昏海岸、公路、雪后城市边缘、有人造光源的暮色。画面里**同时有冷暖两种元素**时效果最好
- 纯绿色森林场景会被推得偏青,不好看——转用 moody-forest-landscape
- 有人物出镜时肤色会被高光推暖,一般是加分项;肤色过橙就 `--strength 0.75`
