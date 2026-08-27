# 中式命理综合分析大师（Claude Code Skill）

一个给 Claude Code / Claude Agent SDK 用的中式命理 skill：用户随口一句「帮我算算」「这个梦什么意思」「我俩合不合」，它自动路由到对应命理体系，排盘、解读，最后交付一张**单面水墨立轴 HTML 卡片**。

和市面上「甩一堆术语」的算命工具不同，这个 skill 的设计重心在两件事：

- **排盘交给代码，解读交给模型**。干支换算、节气立年、真太阳时、安星、起卦这类可枚举计算全走本地 Python（`tools/`），杜绝大模型算错农历；取用神、定格局、写解读留给模型。
- **让人看得懂、看得进去**。每个术语首次出现配一句大白话；每个结论必须落到可验证的行为倾向或具体生活场景，而不是「你性格有两面性」这类放谁身上都对的废话。

<p align="center">
  <img src="docs/preview.jpg" width="360" alt="卡片渲染效果">
</p>

## 覆盖的 13 个模块

| | 模块 | 触发词示例 | 最小可算集 |
|---|---|---|---|
| A | 八字四柱 | 算命、八字、四柱、命盘 | 年月日（无时辰也出结果） |
| B | 五行喜忌 | 五行、缺什么、开运颜色方位 | 同 A |
| C | 紫微斗数 | 紫微、命宫、星曜 | 年月日 + **时辰必填** |
| D | 风水堪舆 | 风水、朝向、家居布局 | 朝向/关注点（无需生辰） |
| E | 双重解梦 | 解梦、梦见 | 梦境描述 |
| F | 合婚配对 | 合婚、姻缘、两人合不合 | 双方生辰 |
| G | 关系分析 | 亲子、婆媳、伴侣相处 | 双方生辰 + 关系类型 |
| H | 择吉起名 | 起名、改名、名字好不好 | 生辰 + 姓氏 |
| I | 择吉择日 | 择日、黄道吉日 | 事项 + 候选日期 |
| J | 六爻占卜 | 六爻、起卦、占一件事 | 所占之事（数字可选） |
| K | 相术 | 面相、手相 | 照片或自述特征 |
| L | 生肖流年 | 生肖、本命年、犯太岁 | 生肖或出生年 |
| M | 求签解签 | 求签、解签、观音签 | 签诗内容 |

A–J 是完整命盘/占卜的深度分析，K–M 是门槛低的大众入口，解读时会顺势引导用户补生辰去做完整命盘。

**渐进式交互**是贯穿全部模块的机制：信息不全不阻塞、不拒答——先按已有信息出一版结果，再说清「补时辰能多看到什么」，用户补了再重排并说明新版精准在哪。

## 安装

```bash
git clone https://github.com/singawonderfulsong/chinese-mingli-skill.git
```

把整个目录放进 Claude Code 的 skills 目录：

```bash
# 个人级（对所有项目生效）
cp -R chinese-mingli-skill ~/.claude/skills/chinese-mingli

# 或项目级（只对当前项目生效）
cp -R chinese-mingli-skill <你的项目>/.claude/skills/chinese-mingli
```

装排盘引擎的依赖（可选但强烈建议，见下文「两条排盘路径」）：

```bash
pip install sxtwl
```

之后在 Claude Code 里直接说「算一下我的八字，1990 年 3 月 18 日上午 9 点，男，北京」，skill 会自动触发。

## 用法

最省事的方式是自然语言，skill 从话里提取信息：

```
帮我算算，农历 1993 年 8 月 20 日辰时，女，成都
我梦见自己在爬一座怎么也爬不到顶的山，最近在换工作
我 1990 年的，属马，2026 年是不是犯太岁
```

也可以只调排盘引擎，拿结构化 JSON 自己用：

```bash
python3 tools/cli.py bazi   --calendar solar --datetime "1992-03-18 09:20" --gender male --birthplace 北京
python3 tools/cli.py bazi   --calendar lunar --datetime "1993-08-20 08:30" --gender female
python3 tools/cli.py ziwei  --calendar solar --datetime "1992-03-18 09:20" --gender male --birthplace 北京
python3 tools/cli.py liuyao --number 618 --timestamp "2026-08-27 14:05:00"
python3 tools/cli.py taisui --shengxiao 马 --target-year 2026
```

`bazi` 输出含四柱（天干地支/藏干/十神/纳音/空亡）、五行统计、身强弱打分、用神候选、神煞、起运岁数与大运流年序列。`--birthplace` 对 `bazi` 与 `ziwei` 都生效、共用同一份经度表做真太阳时校正；缺 `--gender` 则不排大运，缺时辰则只排三柱——都按缺项降级，不报错。

失败一律非零退出并把原因写到 stderr（缺 `sxtwl`、日期格式错、紫微缺时辰等）。

> 注意：`tools/` 下 4 个 `*_paipan.py`／`*_qigua.py`／`taisui.py` 文件顶层带框架的 `@tool` 装饰器，直接 `python3 bazi_paipan.py` 会 `NameError: tool`。**`cli.py` 是唯一的命令行入口**，它提供 `tool`/`ToolResult` 的最小 shim 后调用其中的 `compute_*()` 纯函数。`solar_time.py` 是普通模块（无 `@tool`），由八字与紫微两个引擎共同加载。

## 两条排盘路径

skill 会先探测环境，再二选一，**两条路的卡片产出必须长得一样**：

- **路径 A（有代码执行能力，首选）**：走 `tools/cli.py`。快、且不会在节气/闰月/子时换日这些边界上算错。
- **路径 B（无沙箱 / 工具报错）**：降级为纯模型推理 + `references/` 里的典籍表格，按主流通行法直接定论。

路径 A 的工具只出**排盘结构与候选结论**——`strength` 和 `yongshen` 都标为候选，`is_borderline=true` 的边界命例交由模型依全局定性微调。取用神定夺、格局层次、解读与写作一律由模型完成，工具 JSON 不会被直接搬进卡片。这是刻意的分工：代码给量化基线，人给边界判断。

## 目录结构

```
SKILL.md                    # 主文件：核心原则、路由表、渐进式机制、交付规范
references/                 # 16 个典籍与方法论文件，按需读取（命中哪个模块读哪节）
  module-frameworks.md      #   A–M 各模块分析框架 + 每模块该读哪些 reference
  classical-texts.md        #   八字理论与典籍断语
  wuxing-reference.md       #   五行生克、十神、旺缺
  qiongtong-tiaohou.md      #   《穷通宝典》十干十二月调候用神表
  shenwang-panding.md       #   身强弱量化判定（得令/得地/得势、从格化气）
  shensha.md                #   神煞系统
  ziwei-zhuxing.md          #   紫微 14 主星 + 辅星 + 四化 + 8 格局
  ziwei-fengshui-dream.md   #   紫微起盘 / 风水 / 双重解梦 / 起卦基础
  liuyao-64gua.md           #   六爻 64 卦速查 + 断法
  shengxiao-taisui.md       #   生肖流年太岁
  xiangshu.md               #   面相 + 手相
  qiuqian.md                #   求签解签
  interaction-flow.md       #   各模块渐进式信息分级
  cross-validation.md       #   八字 × 紫微双盘交叉印证方法论
  card-templates.md         #   卡片信息架构
  quotes-library.md         #   共鸣写作引擎 + 12 条写作铁律 + 金句来源库
tools/                      # 确定性排盘计算引擎
  cli.py                    #   唯一命令行入口
  bazi_paipan.py            #   八字四柱（被 D/F/G/H/I/K 复用）
  ziwei_paipan.py           #   紫微定盘安星
  liuyao_qigua.py           #   六爻起卦装卦
  taisui.py                 #   生肖流年太岁
  solar_time.py             #   真太阳时校正 + 360+ 城市经度表（八字/紫微共用，保证口径同源）
card-renderer/              # 卡片渲染
  skeleton.html             #   骨架：完整 CSS + 外壳 + 11 个内容占位符
  README.md                 #   完整渲染规格（改骨架/配色时才需要读）
  assets/basemaps/          #   22 张水墨底图 + manifest（按五行/气质匹配）
  assets/elements/          #   钤印素材 + manifest
```

生成卡片的方式是 `cp card-renderer/skeleton.html` 后 Edit 填 11 个占位符（`{{TITLE}}`、`{{PROFILE_WHO}}`、`{{SECTIONS}}` 等），不重打 CSS。底图按 `manifest.json` 里的 `wuxing`/`mood` 标签与命盘结果打分匹配。

`references/` 全部走按需读取——一次对话通常只命中 1–2 个模块，就只读对应那一节加它标注的 1–2 个 reference，不全量载入。这是为了控上下文，也为了快。

## 设计上的几条硬约束

写在 SKILL.md 里、每次生成都会校验的：

- **全卡正文 ≤2000 字**。框架点逐点都要覆盖，但每点点到即止。
- **免责句全卡只出现一次**，在末尾观心段。不是每段都重复免责。
- **禁用「你会 / 一定 / 注定 / 必」**等命定断言，全程用「倾向 / 能量 / 建议」。
- **卡片正文不出现元话术**。「本工具计算得出」「待权威万年历复核」「待流派确认」这类都不写——要么给确定结论，要么标「待补全」。
- **解读融合成段**，不许拆成「断语：… 白话：… 场景：…」的贴标签三段式。
- **反巴纳姆**：每个解读点须落到可验证的行为倾向或具体生活场景。
- 分区标题只用中文，不加英文副标。

内容红线（健康不诊断、财务不给买卖点、相术不作寿夭断言、太岁不制造恐惧消费、金句必须有真实可考出处）详见 SKILL.md 第六部分。

## 已知限制

- 真太阳时校正未含**均时差**（equation of time，全年 ±16 分钟内）。只按经度与 120°E 的时差粗校，出生时刻正压时辰交界 ±16 分钟内的命例可能差一个时辰。
- `solar_time.py` 的 `CITY_LONGITUDE` 覆盖 360+ 个地级及以上城市，乡镇级生僻地名查不到经度则跳过校正（不报错，`true_solar_time` 返回 null）。
- 六爻**世应爻**用八宫简化定位，完整八宫游魂归魂表待补。
- 底图为 JPEG（1152×2048），卡片渲染宽度 392px，约 2.9x 像素密度。

## 依赖

- Python 3.8+
- [`sxtwl`](https://github.com/yuangu/sxtwl_cpp)（寿星天文历）：阳历↔农历↔干支、节气立年立月、闰月换算。未安装时 skill 走路径 B 兜底，功能不中断但边界精度下降。

## 关于素材

`card-renderer/assets/` 下的 22 张水墨底图与钤印为本项目 AI 生成，随代码一并以 MIT 协议提供。

## 免责

命理分析仅供文化研究与自我参考，非科学预测，不承诺准确率、不保证应验、不替代任何专业意见（医疗、法律、财务）。命盘描述的是倾向，不是判决。

## License

[MIT](LICENSE)
