# xiutu.skill 📷

一套给 Claude Code 用的修图调色 skills。把照片丢给 Claude,说一句想要的风格,它会调用对应 skill 的特调预设脚本完成调色,并给你前后对比图,不满意可以用自然语言继续微调。

> 🦋 **Fable 5 特调** — 本套预设由 Claude Fable 5 优化特调

## 风格一览

四个**风格引擎**,各自可单独用:

| Skill | 风格 | 适合 |
|---|---|---|
| `hamada-airy-portrait` | 滨田英明风日系人像:空气感、轻过曝、低反差、奶油高光、Portra 颗粒 | 人像、亲子、日常 |
| `velvia-vivid-landscape` | 富士 Velvia 正片风:浓郁、通透、深黑场 | 大山大水、日出日落、蓝天 |
| `teal-orange-cinema-landscape` | 电影感青橙:阴影青蓝、高光暖橙、灰底、轻暗角 | 海岸、黄昏、公路 |
| `moody-forest-landscape` | 暗调森系:低明度、雾感墨绿、哑光黑 | 森林、阴天山地、雾雨 |

外加一个**自动调度**(推荐入口):

| Skill | 作用 |
|---|---|
| `xiutu-autopilot` | 看整批缩略图,逐张判断该用哪种风格 + 每张的微调,然后全自动本地出片 |

## 全自动修图(推荐)

一句话把一整个文件夹交给 Claude:

```
帮我把 ~/RAW 这批照片自动修好
```

Claude 会:①把整批 RAW 解码成**一张联系表**;②逐张判读——这张人像欠曝就 `滨田+提亮`,那张雪山就 `Velvia`,黄昏海岸就 `青橙`;③写成 recipe,**全自动本地全分辨率出片**到 `成片/`;④给你一张成片联系表抽查。全程只看两张拼图,不逐张烧 token。

不满意就自然语言改:"第 3 张太暗、换暗调",它只重跑那一张。

手动等价命令:

```bash
python3 .claude/skills/xiutu-autopilot/xiutu.py thumbs ~/RAW --work ~/RAW/_xiutu_work
# (Claude 看 _contactsheet.jpg 写出 recipe.json 后)
python3 .claude/skills/xiutu-autopilot/xiutu.py render ~/RAW/_xiutu_work/recipe.json --sheet
```

## 指定风格用法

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

### 一句话批量试色(推荐)

跟 Claude 说一句就行:

```
用滨田风预览 ~/RAW 这个文件夹的图
```

Claude 会把整批 RAW 缩图秒级处理,**拼成一张带编号的联系表**给你看(不是一张张看,省时省额度)。你回一句"3、5 留下,2 再灰一点",它对选中的图出全分辨率成片:

```
就这几张出成片
```

手动等价命令:

```bash
# 预览:整批缩图 + 拼一张联系表
python3 apply.py ~/RAW/* --preview 1400 -o ~/RAW/_preview/ --contact ~/RAW/_preview/_sheet.jpg
# 定稿:选中的图出全分辨率
python3 apply.py ~/RAW/好片1.CR2 ~/RAW/好片2.CR2 -o 成片/
```

## 依赖

Python 3 + `pillow` + `numpy` +(读 RAW 需要)`rawpy`。Claude 会自动检查并安装;只处理 JPEG/TIFF 可以不装 rawpy。

## 手动运行

每个 skill 目录下的 `apply.py` 都能直接跑,不经过 Claude(这样**完全不消耗对话额度**):

```bash
python3 .claude/skills/hamada-airy-portrait/apply.py 照片.CR2 --preview 2000 --compare
python3 .claude/skills/velvia-vivid-landscape/apply.py *.NEF -o 输出目录/
```

通用参数:`--preview 像素`(缩图快速试色)、`--contact 文件`(整批拼成一张联系表)、`--strength`(0-1 效果强度)、`--exposure`、`--saturation`、`--contrast`、`--grain`、`--compare`(输出左右对比图)。更细的特调直接改各 `apply.py` 顶部带注释的 `PRESET`。
