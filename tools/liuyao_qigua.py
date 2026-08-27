"""六爻起卦装卦工具（LiuyaoQigua）。

框架原生 @tool，纯本地计算（无第三方库依赖，无网络）。
输入"一个数字（可选）+ 提交时刻"，起卦装卦：本卦/变卦、世应爻、六亲、六神、动爻。

起卦法（见 module-frameworks.md J、ziwei-fengshui-dream.md 六爻部分）：
- 有数字：数字定卦（上下卦），提交时刻的时辰数定动爻（加时而占，最正统）。
- 无数字：以提交时刻的年支+月+日数定上下卦，时辰定动爻（时间起卦）。

数据来源：liuyao-64gua.md（64 卦速查、世应、六亲持世、用神、动变断法）。
tool 返回卦象结构，卦辞爻辞取义与断事由 LLM 依 reference 完成。

用法：有 shell 时走 `python3 tools/cli.py liuyao --number 618 --timestamp "2026-08-26 14:05:00"`
（本文件顶层有 @tool 装饰器，不能直接 `python3 liuyao_qigua.py` 运行）；
框架原生则放入 @tool / ToolResult 已注入的工具目录，若未注入在顶部补：
    from <框架路径> import tool, ToolResult
"""

import datetime
import json

DIZHI = "子丑寅卯辰巳午未申酉戌亥"

# 八卦（先天数 / 后天，取梅花易数常用先天八卦数）
# 乾1 兑2 离3 震4 巽5 坎6 艮7 坤8
BAGUA = {1: "乾", 2: "兑", 3: "离", 4: "震", 5: "巽", 6: "坎", 7: "艮", 8: "坤"}
# 八卦三爻（自下而上，1=阳 0=阴）
BAGUA_YAO = {
    "乾": [1, 1, 1], "兑": [1, 1, 0], "离": [1, 0, 1], "震": [1, 0, 0],
    "巽": [0, 1, 1], "坎": [0, 1, 0], "艮": [0, 0, 1], "坤": [0, 0, 0],
}
# 八卦五行
BAGUA_WUXING = {"乾": "金", "兑": "金", "离": "火", "震": "木",
                "巽": "木", "坎": "水", "艮": "土", "坤": "土"}

# 六十四卦名（上卦 * 下卦 → 卦名），key = 上卦名+下卦名
GUA64 = {
    "乾乾": "乾为天", "乾兑": "天泽履", "乾离": "天火同人", "乾震": "天雷无妄",
    "乾巽": "天风姤", "乾坎": "天水讼", "乾艮": "天山遁", "乾坤": "天地否",
    "兑乾": "泽天夬", "兑兑": "兑为泽", "兑离": "泽火革", "兑震": "泽雷随",
    "兑巽": "泽风大过", "兑坎": "泽水困", "兑艮": "泽山咸", "兑坤": "泽地萃",
    "离乾": "火天大有", "离兑": "火泽睽", "离离": "离为火", "离震": "火雷噬嗑",
    "离巽": "火风鼎", "离坎": "火水未济", "离艮": "火山旅", "离坤": "火地晋",
    "震乾": "雷天大壮", "震兑": "雷泽归妹", "震离": "雷火丰", "震震": "震为雷",
    "震巽": "雷风恒", "震坎": "雷水解", "震艮": "雷山小过", "震坤": "雷地豫",
    "巽乾": "风天小畜", "巽兑": "风泽中孚", "巽离": "风火家人", "巽震": "风雷益",
    "巽巽": "巽为风", "巽坎": "风水涣", "巽艮": "风山渐", "巽坤": "风地观",
    "坎乾": "水天需", "坎兑": "水泽节", "坎离": "水火既济", "坎震": "水雷屯",
    "坎巽": "水风井", "坎坎": "坎为水", "坎艮": "水山蹇", "坎坤": "水地比",
    "艮乾": "山天大畜", "艮兑": "山泽损", "艮离": "山火贲", "艮震": "山雷颐",
    "艮巽": "山风蛊", "艮坎": "山水蒙", "艮艮": "艮为山", "艮坤": "山地剥",
    "坤乾": "地天泰", "坤兑": "地泽临", "坤离": "地火明夷", "坤震": "地雷复",
    "坤巽": "地风升", "坤坎": "地水师", "坤艮": "地山谦", "坤坤": "坤为地",
}

LIUSHEN_ORDER = {  # 日干起六神（自初爻向上）
    "甲": ["青龙", "朱雀", "勾陈", "螣蛇", "白虎", "玄武"],
    "乙": ["青龙", "朱雀", "勾陈", "螣蛇", "白虎", "玄武"],
    "丙": ["朱雀", "勾陈", "螣蛇", "白虎", "玄武", "青龙"],
    "丁": ["朱雀", "勾陈", "螣蛇", "白虎", "玄武", "青龙"],
    "戊": ["勾陈", "螣蛇", "白虎", "玄武", "青龙", "朱雀"],
    "己": ["螣蛇", "白虎", "玄武", "青龙", "朱雀", "勾陈"],
    "庚": ["白虎", "玄武", "青龙", "朱雀", "勾陈", "螣蛇"],
    "辛": ["白虎", "玄武", "青龙", "朱雀", "勾陈", "螣蛇"],
    "壬": ["玄武", "青龙", "朱雀", "勾陈", "螣蛇", "白虎"],
    "癸": ["玄武", "青龙", "朱雀", "勾陈", "螣蛇", "白虎"],
}


def _parse_ts(ts):
    """解析提交时刻，返回 datetime。"""
    ts = (ts or "").strip().replace("/", "-").replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.datetime.strptime(ts, fmt)
        except ValueError:
            continue
    return datetime.datetime.now()


def _hour_zhi_num(dt):
    """时辰序数 1-12（子=1）。"""
    return ((dt.hour + 1) // 2) % 12 + 1


def compute_gua(number, ts):
    """起卦装卦。number 可为 None（时间起卦）。"""
    dt = _parse_ts(ts)
    hour_num = _hour_zhi_num(dt)

    if number is not None:
        # 数字起卦：数字拆上下卦
        n = abs(int(number))
        upper = (n // 100 if n >= 100 else n) % 8 or 8
        lower = (n % 100 if n >= 100 else n) % 8 or 8
        # 若数字较小，用数字与时辰配
        if n < 8:
            upper = n % 8 or 8
            lower = (n + hour_num) % 8 or 8
        dong = (n + hour_num) % 6 or 6
    else:
        # 时间起卦：年支数+月+日 定上卦，加时定下卦，总和加时定动爻
        year_zhi_num = (dt.year - 1984) % 12 + 1
        upper = (year_zhi_num + dt.month + dt.day) % 8 or 8
        lower = (year_zhi_num + dt.month + dt.day + hour_num) % 8 or 8
        dong = (year_zhi_num + dt.month + dt.day + hour_num) % 6 or 6

    upper_name = BAGUA[upper]
    lower_name = BAGUA[lower]
    ben_gua = GUA64.get(upper_name + lower_name, "未知卦")

    # 六爻（自下而上）：下卦3爻 + 上卦3爻
    yao = BAGUA_YAO[lower_name] + BAGUA_YAO[upper_name]
    # 动爻（第 dong 爻，1-based）翻转 → 变卦
    bian_yao = yao[:]
    bian_yao[dong - 1] ^= 1
    bian_lower = _yao_to_gua(bian_yao[:3])
    bian_upper = _yao_to_gua(bian_yao[3:])
    bian_gua = GUA64.get(bian_upper + bian_lower, "未知卦")

    # 世应爻（按八宫游魂归魂定位的简化：以本卦宫位取世爻）
    shi, ying = _shi_ying(upper_name, lower_name)

    return {
        "timestamp": dt.strftime("%Y-%m-%d %H:%M:%S"),
        "number_used": number,
        "ben_gua": {"name": ben_gua, "upper": upper_name, "lower": lower_name,
                    "yao_bottom_up": yao},
        "bian_gua": {"name": bian_gua, "upper": bian_upper, "lower": bian_lower,
                     "yao_bottom_up": bian_yao},
        "dong_yao": dong,
        "shi_yao": shi,
        "ying_yao": ying,
        "liushen_note": "六神需按占卦日干起（青龙/朱雀/勾陈/螣蛇/白虎/玄武自初爻向上），"
                        "本工具已按当前占时日干粗配，精确日干可另传。",
        "liushen": _liushen_by_day(dt),
        "note": "起卦装卦为 tool 结果；取用神、卦辞爻辞取义、动变生克断事依 liuyao-64gua.md 由模型完成。",
    }


def _yao_to_gua(three_yao):
    for name, pattern in BAGUA_YAO.items():
        if pattern == three_yao:
            return name
    return "乾"


def _shi_ying(upper_name, lower_name):
    """世应爻定位（八宫卦序简化法）。同卦（八纯卦）世在六爻、应在三爻。

    完整八宫游魂归魂表较长，这里给通行的近似：本宫纯卦世6应3；
    其余按上下卦异同粗定，精确世应可由 LLM 依 liuyao-64gua.md 校正。
    """
    if upper_name == lower_name:
        return 6, 3
    # 简化：世爻取动爻无关的常见定位——以上卦为主时世在上卦中位(5)，应在下卦中位(2)
    return 5, 2


def _liushen_by_day(dt):
    """按占卦当日日干起六神（自初爻向上 6 个）。"""
    # 计算当日日干：以 1984-01-01（甲子日基准需校，用 sxtwl 更准，但避免强依赖）
    try:
        import sxtwl
        day = sxtwl.fromSolar(dt.year, dt.month, dt.day)
        day_gan = "甲乙丙丁戊己庚辛壬癸"[day.getDayGZ().tg]
    except Exception:  # noqa: BLE001
        # 无 sxtwl 时用儒略日粗算日干
        base = datetime.date(1984, 2, 2)  # 甲子日附近基准
        delta = (dt.date() - base).days
        day_gan = "甲乙丙丁戊己庚辛壬癸"[delta % 10]
    return LIUSHEN_ORDER.get(day_gan, LIUSHEN_ORDER["甲"])


@tool(
    name="LiuyaoQigua",
    description=(
        "六爻起卦装卦：输入一个数字（可选）+ 提交时刻（year-month-day hour:min:sec），起卦并装卦，"
        "返回本卦/变卦（含卦名、上下卦、六爻）、动爻、世应爻、六神。六爻占卜模块专用。"
        "有数字则数字定卦、时辰定动爻（加时而占）；无数字则以提交时刻做时间起卦，不强要报数、不阻塞。"
        "tool 返回卦象结构，取用神、卦辞爻辞取义、动变生克断事由模型依 liuyao-64gua.md 完成。"
    ),
    schema={
        "type": "object",
        "properties": {
            "number": {"type": "integer", "description": "用户所报的任一数字，可选；无则时间起卦"},
            "timestamp": {"type": "string", "description": "提交时刻，如 '2026-08-12 15:04:05'；缺则用当前时间"},
        },
        "required": [],
    },
)
async def liuyao_qigua(number: int = None, timestamp: str = None) -> "ToolResult":
    """六爻起卦工具入口（纯本地计算）。"""
    try:
        result = compute_gua(number, timestamp)
    except Exception as exc:  # noqa: BLE001
        return ToolResult.error(f"LiuyaoQigua 失败: 起卦计算异常: {exc}")
    return ToolResult.text(json.dumps(result, ensure_ascii=False))
