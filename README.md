# xiutu.skill 📷

一套给 Claude Code 用的修图调色 skills。把照片丢给 Claude,说一句想要的风格,它会调用对应 skill 的特调预设脚本完成调色,并给你前后对比图,不满意可以用自然语言继续微调。

> 🦋 **Fable 5 特调** — 本套预设由 Claude Fable 5 优化特调

## 风格一览

| Skill | 风格 | 适合 |
|---|---|---|
| `hamada-airy-portrait` | 滨田英明风日系人像:空气感、轻过曝、低反差、奶油高光、Portra 颗粒 | 人像、亲子、日常 |
| `velvia-vivid-landscape` | 富士 Velvia 正片风:浓郁、通透、深黑场 | 大山大水、日出日落、蓝天 |
| `teal-orange-cinema-landscape` | 电影感青橙:阴影青蓝、高光暖橙、灰底、轻暗角 | 海岸、黄昏、公路 |
| `moody-forest-landscape` | 暗调森系:低明度、雾感墨绿、哑光黑 | 森林、阴天山地、雾雨 |

## 用法

在本仓库目录里启动 Claude Code,然后直接说:

```
把 ~/Photos/portrait.jpg 修成滨田英明那种日系感
```

```
这张风光照帮我调浓一点,要通透
```

Claude 会自动匹配 skill、跑出成片和对比图。接着用自然语言微调即可:"太亮了""颗粒少一点""再灰一点"。

想在任何目录都能用,把 skills 装到用户级:

```bash
cp -r .claude/skills/* ~/.claude/skills/
```

## RAW 支持(4000 万像素也能直接用)

脚本直接读 RAW —— `CR2/CR3 / NEF / ARW / RAF / RW2 / ORF / DNG` 等主流格式,用相机记录的白平衡 + 16bit 解码,颜色更准、调色不易断层。不用先导出 JPEG。

只有一点要注意:**全分辨率一张要 20~50 秒**,所以试色时先用预览、定稿再出全图:

```bash
# 1) 小图秒级试色(长边缩到 2000),反复调参
python3 .claude/skills/velvia-vivid-landscape/apply.py 照片.CR2 --preview 2000 --compare

# 2) 满意后对全分辨率跑一次,批量整个文件夹
python3 .claude/skills/velvia-vivid-landscape/apply.py ~/RAW/*.CR2 -o 成片/
```

跟 Claude 对话时也一样:让它先用 `--preview` 出小图给你看,你说"就这个",再让它出全图。这样又快又省(见下)。

## 依赖

Python 3 + `pillow` + `numpy` +(读 RAW 需要)`rawpy`。Claude 会自动检查并安装;只处理 JPEG/TIFF 可以不装 rawpy。

## 手动运行

每个 skill 目录下的 `apply.py` 都能直接跑,不经过 Claude(这样**完全不消耗对话额度**):

```bash
python3 .claude/skills/hamada-airy-portrait/apply.py 照片.CR2 --preview 2000 --compare
python3 .claude/skills/velvia-vivid-landscape/apply.py *.NEF -o 输出目录/
```

通用参数:`--preview 像素`(缩图快速试色)、`--strength`(0-1 效果强度)、`--exposure`、`--saturation`、`--contrast`、`--grain`、`--compare`(输出左右对比图)。更细的特调直接改各 `apply.py` 顶部带注释的 `PRESET`。
