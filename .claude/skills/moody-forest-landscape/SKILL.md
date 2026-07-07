---
name: moody-forest-landscape
description: Moody 暗调森林风光调色——低明度、雾感墨绿、压暗高光、哑光黑、重暗角,适合森林、阴天山地、雾景、雨天。当用户要求"暗调""森系""情绪风光""moody""高级灰"时使用。
---

# Moody 暗调森林风光调色

北欧/森系摄影师的暗调配方,预设已特调:

- **暗**:整体 -0.35EV,情绪从暗部来;高光压到 235,天空不刺眼
- **墨绿**:阴影渗墨绿,饱和度砍到 0.78,绿色沉下去
- **哑光**:黑场抬 10,雾面质感;清晰度 0.2 保住雾里的层次
- **一丝暖**:高光留微暖,画面不死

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

## 调参对照

| 用户反馈 | 怎么调 |
|---|---|
| "太暗了" | `--exposure -0.15`(预设 -0.35)或 `--exposure 0` |
| "想更压抑/更暗" | `--exposure -0.55` |
| "颜色太灰了" | `--saturation 0.88`(预设 0.78) |
| "暗角太重" | 改 `PRESET` 里 `vignette=0.12` |
| "绿色不够沉" | 改 `PRESET`:`shadow_color=(-14, 5, 2)` |

更细的特调直接改 `apply.py` 顶部 `PRESET`,每项有注释。

## 审美提示

- 最适合:雾中森林、阴天山地、雨后、清晨。原片光比越柔效果越好
- **大晴天蓝天白云不适合**这个风格,压暗后天空会脏——转用 velvia 或 teal-orange
- 原片本来就欠曝的,先把 `--exposure` 提到 0 再看,别暗上加暗
