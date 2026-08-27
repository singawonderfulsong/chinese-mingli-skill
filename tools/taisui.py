"""太岁流年工具（Taisui）。

框架原生 @tool，纯本地计算（无第三方库依赖，无网络）。
输入生肖或出生年 + 目标年，返回本命生肖与流年地支的犯太岁关系（值/冲/刑/害/破）与三合六合。

数据来源：shengxiao-taisui.md（值冲刑害破 + 三合六合规则）。
红线：犯太岁只是生肖与流年地支的关系，非必然应凶——本工具只给关系事实，吉凶轻重的解读由 LLM 结合完整命盘完成。

用法：有 shell 时走 `python3 tools/cli.py taisui --shengxiao 马 --target-year 2026`
（本文件顶层有 @tool 装饰器，不能直接 `python3 taisui.py` 运行）；
框架原生则放入 @tool / ToolResult 已注入的工具目录，若未注入在顶部补：
    from <框架路径> import tool, ToolResult
"""

import datetime
import json

DIZHI = "子丑寅卯辰巳午未申酉戌亥"
SHENGXIAO = ["鼠", "牛", "虎", "兔", "龙", "蛇", "马", "羊", "猴", "鸡", "狗", "猪"]
SX_TO_ZHI = {sx: DIZHI[i] for i, sx in enumerate(SHENGXIAO)}

# 六冲：相隔 6 位
# 六合：子丑、寅亥、卯戌、辰酉、巳申、午未
LIUHE = {"子": "丑", "丑": "子", "寅": "亥", "亥": "寅", "卯": "戌", "戌": "卯",
         "辰": "酉", "酉": "辰", "巳": "申", "申": "巳", "午": "未", "未": "午"}
# 三合局
SANHE = {"申": "申子辰", "子": "申子辰", "辰": "申子辰",
         "寅": "寅午戌", "午": "寅午戌", "戌": "寅午戌",
         "巳": "巳酉丑", "酉": "巳酉丑", "丑": "巳酉丑",
         "亥": "亥卯未", "卯": "亥卯未", "未": "亥卯未"}
# 相刑：子卯（无礼之刑）、寅巳申（无恩之刑）、丑戌未（恃势之刑）、辰午酉亥（自刑）
XING = {
    "子": ["卯"], "卯": ["子"],
    "寅": ["巳", "申"], "巳": ["寅", "申"], "申": ["寅", "巳"],
    "丑": ["戌", "未"], "戌": ["丑", "未"], "未": ["丑", "戌"],
    "辰": ["辰"], "午": ["午"], "酉": ["酉"], "亥": ["亥"],
}
# 相害（六害）：子未、丑午、寅巳、卯辰、申亥、酉戌
HAI = {"子": "未", "未": "子", "丑": "午", "午": "丑", "寅": "巳", "巳": "寅",
       "卯": "辰", "辰": "卯", "申": "亥", "亥": "申", "酉": "戌", "戌": "酉"}
# 相破：子酉、午卯、辰丑、戌未、寅亥、巳申
PO = {"子": "酉", "酉": "子", "午": "卯", "卯": "午", "辰": "丑", "丑": "辰",
      "戌": "未", "未": "戌", "寅": "亥", "亥": "寅", "巳": "申", "申": "巳"}


def _year_to_zhi(year):
    """公元年 → 地支（1984 甲子，子）。"""
    return DIZHI[(year - 1984) % 12]


def _chong(zhi):
    return DIZHI[(DIZHI.index(zhi) + 6) % 12]


def compute_taisui(benming_zhi, target_year):
    """本命地支 vs 目标年地支的太岁关系。"""
    year_zhi = _year_to_zhi(target_year)

    relations = []          # 犯太岁关系（力量：冲≥值≥刑≥害≥破）
    if year_zhi == benming_zhi:
        relations.append("值太岁")
    if _chong(benming_zhi) == year_zhi:
        relations.append("冲太岁")
    if year_zhi in XING.get(benming_zhi, []):
        relations.append("刑太岁")
    if HAI.get(benming_zhi) == year_zhi:
        relations.append("害太岁")
    if PO.get(benming_zhi) == year_zhi:
        relations.append("破太岁")

    combos = []             # 和合关系（吉）
    if LIUHE.get(benming_zhi) == year_zhi:
        combos.append("六合")
    if SANHE.get(benming_zhi) == SANHE.get(year_zhi) and benming_zhi != year_zhi:
        combos.append("三合")

    return {
        "benming_zhi": benming_zhi,
        "benming_shengxiao": SHENGXIAO[DIZHI.index(benming_zhi)],
        "target_year": target_year,
        "target_year_zhi": year_zhi,
        "target_year_shengxiao": SHENGXIAO[DIZHI.index(year_zhi)],
        "fan_taisui": relations,                    # 空列表=当年不犯太岁
        "combos": combos,
        "strength_order": "冲≥值≥刑≥害≥破",
        "note": "犯太岁仅为生肖与流年地支的关系，非必然应凶；吉凶轻重须结合完整八字大运解读。",
    }


@tool(
    name="Taisui",
    description=(
        "太岁流年：输入生肖（如'虎'）或出生年 + 目标年份，返回本命与流年地支的犯太岁关系"
        "（值/冲/刑/害/破，力量冲≥值≥刑≥害≥破）与三合六合。生肖流年模块凡有生肖或出生年即可调用。"
        "fan_taisui 为空列表表示当年不犯太岁。仅给关系事实，吉凶轻重由模型结合完整命盘解读——"
        "不得据此制造'不化解必有灾'的恐惧。"
    ),
    schema={
        "type": "object",
        "properties": {
            "shengxiao": {"type": "string", "description": "生肖，如 鼠/牛/虎…猪；与 birth_year 二选一"},
            "birth_year": {"type": "integer", "description": "出生公元年，如 1986；与 shengxiao 二选一"},
            "target_year": {"type": "integer", "description": "目标年份，缺省为今年"},
        },
        "required": [],
    },
)
async def taisui(shengxiao: str = None, birth_year: int = None, target_year: int = None) -> "ToolResult":
    """太岁流年工具入口（纯本地计算）。"""
    if not target_year:
        target_year = datetime.date.today().year

    if shengxiao:
        sx = shengxiao.strip().replace("生肖", "").replace("属", "")
        if sx not in SX_TO_ZHI:
            return ToolResult.error(f"Taisui 失败: 无法识别生肖 '{shengxiao}'（应为 鼠/牛/虎…猪 之一）")
        benming_zhi = SX_TO_ZHI[sx]
    elif birth_year:
        benming_zhi = _year_to_zhi(int(birth_year))
    else:
        return ToolResult.error("Taisui 失败: 需提供 shengxiao 或 birth_year 之一")

    try:
        result = compute_taisui(benming_zhi, int(target_year))
    except Exception as exc:  # noqa: BLE001
        return ToolResult.error(f"Taisui 失败: 计算异常: {exc}")

    return ToolResult.text(json.dumps(result, ensure_ascii=False))
