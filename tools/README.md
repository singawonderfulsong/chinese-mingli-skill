# 排盘工具（tools/）

本目录是命理 skill 的**确定性计算引擎**，把干支换算、四柱、大运、安星、起卦、太岁等一切可枚举计算，从「LLM 纯推理」迁为「本地 Python 计算」。解决排盘**耗时过长**与**边界易错**两大问题；LLM 只保留取用神定夺、解读与共鸣写作。

启用条件与降级规则见 `../SKILL.md` 第零部分「排盘计算铁律」：**有代码执行能力时走本目录（路径 A）；无沙箱或工具报错时降级为 `references/` 典籍表格 + LLM 推理（路径 B）**。两条路的卡片产出必须一致。

## 两种调用方式

| 环境 | 入口 | 说明 |
|---|---|---|
| **有 shell（Claude Code 等）** | **`python3 tools/cli.py <module> …`** | **日常用这个。**4 个工具文件模块顶层就有 `@tool` 装饰器与 `async def`，`python3 bazi_paipan.py` 会直接 `NameError: tool`；`cli.py` 提供 `tool`/`ToolResult` 的最小 shim 并调用其中的 `compute_*()` 纯函数，结果以 JSON 打到 stdout |
| 框架原生 | `@tool` 自动注册 | 见下「接入方式」，工具文件本身无需改动 |

```bash
python3 tools/cli.py bazi   --calendar solar --datetime "1992-03-18 09:20" --gender male --birthplace 北京
python3 tools/cli.py ziwei  --calendar solar --datetime "1992-03-18 09:20" --gender male --birthplace 北京   # 时辰必填
python3 tools/cli.py liuyao --number 618 --timestamp "2026-08-26 14:05:00"
python3 tools/cli.py taisui --shengxiao 马 --target-year 2026
python3 tools/cli.py taisui --birth-year 1990 --target-year 2026
```

`--calendar lunar` 走农历，农历闰月加 `--leap-month`；缺 `--gender` 则不排大运，缺 `--birthplace` 则无真太阳时校正（均不报错，按缺项降级）。失败一律**非零退出**并把原因写到 stderr（如缺 `sxtwl`、日期格式错、紫微缺时辰），调用方据此转路径 B，**不要把失败当成"算不出来"而含糊其辞**。

`--birthplace` 对 `bazi` 与 `ziwei` 都生效，两者共用 `solar_time.py` 的同一份经度表与同一套校正算法。**双盘印证时两条命令传同一个出生地即可**，两盘的 `true_solar_time` 会完全相同——核这一句就能确认口径一致（详见 `../references/cross-validation.md` 第七部分）。

## 4 个工具

| 文件 | 工具名 | `cli.py` 子命令 | 覆盖模块 | 依赖 |
|---|---|---|---|---|
| `bazi_paipan.py` | `BaziPaipan` | `bazi` | A 八字 / B 五行，并被 D 风水 / F 合婚 / G 关系 / H 起名 / I 择日 / K 相术复用 | `sxtwl` |
| `ziwei_paipan.py` | `ZiweiPaipan` | `ziwei` | C 紫微（时辰必填） | `sxtwl` |
| `liuyao_qigua.py` | `LiuyaoQigua` | `liuyao` | J 六爻 | 无（`sxtwl` 可选，用于精确日干） |
| `taisui.py` | `Taisui` | `taisui` | L 生肖流年 | 无 |

> F 合婚 / G 关系需双方命盘：对两人各跑一次 `cli.py bazi`，再由 LLM 做生克、十神互补、用神互补、生肖合冲、大运交叠五点比对（工具不做双人比对）。

另有 `solar_time.py`——**普通模块，没有 `@tool` 装饰器**，不注册为工具。它存放城市经度表与真太阳时校正函数，由 `bazi_paipan.py` 与 `ziwei_paipan.py` 按路径共同加载，保证两盘经度口径同源。框架原生接入时这个文件也要一起放进工具目录（两个 `*_paipan.py` 按同目录相对路径找它）。

## 接入方式（框架原生）

这些文件放入框架中 `@tool` / `ToolResult` 已注入的工具目录即可注册。若未自动注入，在文件顶部补：

```python
from <框架路径> import tool, ToolResult
```

排盘是**纯本地计算**（不像地图工具需打 MCP/HTTP），函数体内直接算完 `return ToolResult.text(json.dumps(...))`，无网络往返。

## 依赖安装

```bash
pip install sxtwl lunar_python
```

`sxtwl`（寿星天文历）负责阳历↔农历↔干支、节气立年立月、闰月换算。若运行环境无法安装，各工具会返回明确 error（经 `cli.py` 则非零退出），skill 侧按第零部分铁律降级到路径 B：`references/` 典籍表格 + LLM 推理兜底。

（`lunar_python` 为可选增强，当前 4 个工具不强依赖，仅装 `sxtwl` 即可跑通全部子命令。）

## 候选 + LLM 微调（关键设计）

`BaziPaipan` 的 `strength`（身强弱）与 `yongshen_candidates`（用神）均为**候选**：
- 非边界命例：LLM 可直接采用。
- `strength.is_borderline = true`（接近中和 / 疑似从格化气）：LLM 须依全局做最终定性微调，不当定论。

这保住了命理专业弹性——代码给量化基线，人给边界判断。

## 单测

各文件的 `compute_*()` 纯函数可脱离框架直接测（`cli.py` 即用 stub 顶掉 `@tool`/`ToolResult` 后调用它们）。已验证：
- 八字：立春当日、农历闰月、子时换日（23:30）、缺时辰/缺性别降级、精确起运岁数（距节气天数 /3）。
- 紫微：命宫/身宫/五行局/十四主星 + 辅佐煞星（左辅右弼/文昌文曲/天魁天钺/禄存擎羊陀罗/火星铃星）/四化落宫。
- 真太阳时：两盘同地同结果（乌鲁木齐 11:05 → 08:55，两盘均命宫亥/金四局口径）；校正跨日（喀什 00:30 → 前一日 21:34、牡丹江 23:50 → 次日 00:28）日期同步平移；生僻地名静默跳过、不报错；不传出生地时结果与改动前一致（回归）。
- 六爻：数字起卦 + 时间起卦两路。
- 太岁：2026 丙午年各生肖值/冲/刑/害/破。

## 已知可增强项（非阻塞）

- 六爻**世应爻**用八宫简化定位；完整八宫游魂归魂表可后续补，或由 LLM 依 `liuyao-64gua.md` 校正。
- `solar_time.py` 的 `CITY_LONGITUDE` 覆盖 360+ 个地级及以上城市（偏西省份尽量全），乡镇级生僻地名无经度则跳过真太阳时校正（不报错，`true_solar_time` 返回 `null`）。
- 经度校正未含**均时差**（equation of time，全年 ±16 分钟内）。对定时辰足够，只有出生时刻正压时辰交界±16 分钟时才可能差一个时辰。
