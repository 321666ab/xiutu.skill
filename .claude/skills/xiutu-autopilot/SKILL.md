---
name: xiutu-autopilot
description: 自动修图调度——看一批 RAW/JPEG 的缩略图,逐张判断该用哪种风格(滨田人像/Velvia风光/青橙电影/暗调森系)并给出每张的微调参数,然后全自动本地出片。当用户要求"自动修图""帮我把这批RAW修好""一键修一批""看图给修图意见""批量自动出片"时使用。
---

# xiutu 自动修图调度

把一堆 RAW 交给你,你看图、逐张定方案、本地全自动出片。四种风格引擎已内置在同目录的 `xiutu.py` 里(滨田人像 / Velvia 风光 / 青橙电影 / 暗调森系),你只负责"当摄影指导":判断每张该怎么修。

**全自动模式**:判读完直接出片,不必等用户逐张确认;最后给一张成片联系表供抽查。

## 依赖

`python3 -c "import PIL, numpy, rawpy"`,缺则 `pip install pillow numpy rawpy`。

## 流程(四步)

假设脚本与本文件同目录,用户给了一个文件夹 `<DIR>`(或一组图片)。

### 1. 出缩略图联系表(中性、未调色)

```bash
python3 xiutu.py thumbs <DIR> --work <DIR>/_xiutu_work
```

生成 `<DIR>/_xiutu_work/_contactsheet.jpg`(全批拼成一张,带编号)和 `manifest.json`(编号↔文件路径)。

### 2. 只读那一张联系表判读

**只读 `_contactsheet.jpg` 这一张**,逐张判断。**不要逐张读原图或全分辨率**——费 token 且没必要。看不清细节时才单独调个别原图。

判读逻辑(先选风格,再看这张的具体问题加微调):

| 看到什么 | 选风格 |
|---|---|
| 人物、亲子、肤色为主 | `hamada` |
| 大山大水、蓝天、日出日落、秋色、雪山 | `velvia` |
| 海岸、黄昏、公路、城市暮色、冷暖并存 | `tealorange` |
| 森林、雾、阴天、雨后、需要情绪 | `moody` |

| 这张的问题 | 微调 override |
|---|---|
| 偏暗/欠曝 | `"exposure": +0.2 ~ +0.5` |
| 偏亮/过曝 | `"exposure": -0.2 ~ -0.4` |
| 偏黄/偏蓝(白平衡不准) | `"temp": ±(3~10)` 暖为正 |
| 偏绿/偏洋红 | `"tint": ±(3~8)` 洋红为正 |
| 灰、不通透 | `"contrast": 比预设 +6~+10` |
| 颜色过艳/怕溢色 | `"saturation": 调低` 或 `"strength": 0.7~0.85` |
| 整体想收一点 | `"strength": 0.7~0.85` |

### 3. 写 recipe.json

用 `manifest.json` 的路径,给每张定 `style` + 可选 `overrides` / `strength` / `note`:

```json
{
  "outdir": "<DIR>/成片",
  "items": [
    {"file": "<DIR>/IMG_001.CR2", "style": "hamada", "overrides": {"exposure": 0.25}, "note": "人像欠曝,滨田+提亮"},
    {"file": "<DIR>/IMG_002.CR2", "style": "velvia", "note": "雪山,正片浓郁"},
    {"file": "<DIR>/IMG_003.CR2", "style": "tealorange", "strength": 0.8, "note": "黄昏海岸,青橙收一点"}
  ]
}
```

`overrides` 可改预设里任意键:`exposure/temp/tint/contrast/black_point/white_point/saturation/vibrance/clarity/glow/vignette/grain`。不写就用该风格默认。

### 4. 全分辨率出片 + 成片联系表

```bash
python3 xiutu.py render <DIR>/_xiutu_work/recipe.json --sheet
```

成片进 `<DIR>/成片/`(命名 `原名_风格.jpg`)。**只读一次** `<DIR>/成片/_result_sheet.jpg` 抽查,按编号汇报:每张用了什么风格、做了什么调整。全分辨率一张 20~50 秒,批量耐心等。

## 收尾与修正

- 汇报时按"1. 人像→滨田+提亮;2. 雪山→Velvia……"的形式,让用户一眼看懂你给每张的判断
- 用户说"第 3 张太暗了/换个风格"→ 只改 recipe 里那一条,重跑 render(可只对那张跑),更新成片联系表
- 用户想整体收敛→ 给相关条目加 `strength`,或整体降一档

## 边界

- 这是**全局调色 + 风格套用**,不做人脸磨皮、液化、抠图、局部擦除。用户要这些先说明做不了
- 拿不准风格时,人像默认 `hamada`、自然风光默认 `velvia`,别硬套青橙/暗调到不合适的场景
- RAW 用相机白平衡解码;若原片白平衡本身很偏,靠 `temp/tint` override 校正
