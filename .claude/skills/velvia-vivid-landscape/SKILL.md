---
name: velvia-vivid-landscape
description: 富士 Velvia 正片风浓郁风光调色——高饱和、深黑场、硬朗 S 曲线、通透清晰,适合大山大水、日出日落、蓝天白云。当用户要求"风光修图""颜色浓一点""正片风""Velvia""通透"时使用。
---

# Velvia 浓郁风光调色

复刻富士 Velvia 50 反转片的风光味,预设已特调:

- **浓**:饱和度 1.28 + vibrance 0.15(vibrance 防止本来就浓的天空/晚霞溢出断层)
- **硬**:S 曲线 +18,黑场下压 6,颜色立得起来
- **透**:大半径清晰度 0.25,去灰增通透
- **尾调**:阴影一丝冷洋红——Velvia 的标志性暗部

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
| "太艳了" | `--saturation 1.15` 或 `--strength 0.7` |
| "还要更浓" | `--saturation 1.4`(注意检查天空有没有断层) |
| "暗部死黑" | `--contrast 10`(预设 18),或改 `PRESET` 里 `black_point=0` |
| "想亮一点" | `--exposure 0.2` |

更细的特调直接改 `apply.py` 顶部 `PRESET`,每项有注释。

## 审美提示

- 最适合:雪山、蓝天、日出日落、秋色、海。**不适合**人像(肤色会橙红)和雾景(用 moody-forest-landscape)
- 原片如果已经很浓(手机 HDR 直出),先 `--strength 0.6` 起步
- 大面积绿色植物容易艳得发假,绿多的场景降到 `--saturation 1.15`
