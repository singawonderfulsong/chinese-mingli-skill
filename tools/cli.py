#!/usr/bin/env python3
"""命令行运行器：让 tools/ 下的 4 个排盘工具在「有 shell 的环境」里直接可用。

背景：bazi_paipan.py 等 4 个文件是为框架原生 `@tool` 写的（模块顶层就有 `@tool(...)`
装饰器、`async def`、`ToolResult`，均由框架注入）。因此它们**无法**用
`python3 bazi_paipan.py` 直接跑（会 NameError: tool）。

本 runner 提供 `tool` / `ToolResult` 的最小 shim，加载目标模块后直接调用其中的纯计算函数
（compute_bazi / compute_ziwei / compute_gua / compute_taisui），把结果以 JSON 打到 stdout。
这样两条路都通：框架环境仍走 @tool 注册，Claude Code 等有 shell 的环境走本 runner。
4 个工具文件本身不需要任何改动。

用法：
  python3 tools/cli.py bazi   --calendar solar --datetime "1992-03-18 09:20" --gender male --birthplace 北京
  python3 tools/cli.py ziwei  --calendar solar --datetime "1992-03-18 09:20" --gender male --birthplace 北京
  python3 tools/cli.py liuyao --number 618 --timestamp "2026-08-26 14:05:00"
  python3 tools/cli.py taisui --shengxiao 马 --target-year 2026
  python3 tools/cli.py taisui --birth-year 1990 --target-year 2026

`--birthplace` 对 bazi / ziwei 都生效且共用同一份经度表（tools/solar_time.py），
双盘印证时两条命令传同一个出生地即可，两盘时辰口径自动一致。

失败即非零退出并把原因打到 stderr（如缺 sxtwl），调用方据此按 skill 降级红线
改用 references 典籍表格 + LLM 推理兜底，不要静默当成算不出来。
"""

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def _shim():
    """框架注入的 `tool` / `ToolResult` 的最小替身，仅供独立运行时满足模块顶层装饰器。"""

    def tool(*_a, **_kw):
        def _deco(fn):
            return fn

        return _deco

    class ToolResult:  # noqa: N801
        @staticmethod
        def error(msg):
            raise RuntimeError(msg)

        @staticmethod
        def text(s):
            return s

    return {"tool": tool, "ToolResult": ToolResult}


def _load(filename):
    """加载 tools/ 下的工具模块，返回其命名空间（不经 import 机制，避免框架路径依赖）。"""
    path = os.path.join(HERE, filename)
    ns = dict(_shim())
    ns["__name__"] = "_mingli_tool"
    ns["__file__"] = path
    with open(path, encoding="utf-8") as fh:
        exec(compile(fh.read(), path, "exec"), ns)  # noqa: S102
    return ns


def _run(args):
    if args.module == "bazi":
        ns = _load("bazi_paipan.py")
        return ns["compute_bazi"](
            args.calendar,
            args.datetime,
            gender=args.gender,
            birthplace=args.birthplace,
            is_leap_month=args.leap_month,
        )

    if args.module == "ziwei":
        if not args.datetime or len(args.datetime.strip()) <= 10:
            raise SystemExit(
                "ziwei 需要生时：紫微定命宫必须用时辰，无时辰无法起盘。"
                "请按 skill C 模块降级用 bazi 先出结果，不要硬编时辰凑盘。"
            )
        ns = _load("ziwei_paipan.py")
        return ns["compute_ziwei"](
            args.calendar,
            args.datetime,
            gender=args.gender,
            is_leap_month=args.leap_month,
            birthplace=args.birthplace,
        )

    if args.module == "liuyao":
        ns = _load("liuyao_qigua.py")
        return ns["compute_gua"](args.number, args.timestamp)

    # taisui
    ns = _load("taisui.py")
    if args.shengxiao:
        sx = args.shengxiao.strip().replace("生肖", "").replace("属", "")
        if sx not in ns["SX_TO_ZHI"]:
            raise SystemExit(f"无法识别生肖 '{args.shengxiao}'（应为 鼠/牛/虎…猪 之一）")
        zhi = ns["SX_TO_ZHI"][sx]
    elif args.birth_year:
        zhi = ns["_year_to_zhi"](args.birth_year)
    else:
        raise SystemExit("taisui 需提供 --shengxiao 或 --birth-year 之一")
    import datetime as _dt

    return ns["compute_taisui"](zhi, args.target_year or _dt.date.today().year)


def main():
    p = argparse.ArgumentParser(
        description="命理排盘工具命令行运行器（bazi / ziwei / liuyao / taisui）"
    )
    p.add_argument("module", choices=["bazi", "ziwei", "liuyao", "taisui"], help="要运行的排盘工具")
    p.add_argument("--calendar", default="solar", choices=["solar", "lunar"], help="历法，默认阳历")
    p.add_argument("--datetime", dest="datetime", help="生辰 'YYYY-MM-DD' 或 'YYYY-MM-DD HH:MM'")
    p.add_argument("--gender", choices=["male", "female"], help="性别，缺则不排大运")
    p.add_argument("--birthplace", help="出生地，用于真太阳时校正（bazi/ziwei 共用），缺则不校正")
    p.add_argument("--leap-month", dest="leap_month", action="store_true", help="农历闰月")
    p.add_argument("--number", type=int, help="六爻所报数字，缺则时间起卦")
    p.add_argument("--timestamp", help="六爻提交时刻 'YYYY-MM-DD HH:MM:SS'")
    p.add_argument("--shengxiao", help="太岁：本命生肖")
    p.add_argument("--birth-year", dest="birth_year", type=int, help="太岁：出生年")
    p.add_argument("--target-year", dest="target_year", type=int, help="太岁：目标流年，默认今年")
    args = p.parse_args()

    if args.module in ("bazi", "ziwei") and not (args.datetime or "").strip():
        raise SystemExit(f"{args.module} 需要 --datetime")

    try:
        result = _run(args)
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        print(
            f"排盘失败: {exc}\n"
            "→ 按 skill 第零部分降级红线：改用 references 典籍表格 + LLM 推理兜底排盘，"
            "不要静默跳过、也不要把失败当成算不出结果。",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc

    print(json.dumps(result, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
