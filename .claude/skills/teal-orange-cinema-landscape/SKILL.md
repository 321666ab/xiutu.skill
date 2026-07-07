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

1. 确认依赖:`python3 -c "import PIL, numpy"`,缺则 `pip install pillow numpy`
2. 运行(脚本与本文件同目录):

   ```bash
   python3 apply.py 照片.jpg --compare
   ```

3. 发 `*_compare.jpg` 给用户确认,按反馈调参重跑;批量输出用 `-o 目录/`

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
